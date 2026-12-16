"""Prepare an approved Linux client export and launcher for GitHub Pages."""
import argparse
import base64
import hashlib
import shutil
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from client_install import MANIFEST, InstallError, copy_file, metadata, read_json, version, version_key, write_json
from package_client_launcher import package
from retain_pages_release import STABLE_LAUNCHER, retain_previous
from release_news import NEWS_FILE, NEWS_LIMIT, next_archive
from hosted_release import (
    BUNDLE_FORMAT, CHANNEL, CHANNEL_FILE, DEFAULT_URL, DELTA_LIMIT, LAUNCHER_FEED, LAUNCHER_FORMAT,
    GITHUB_BUNDLES, MAX_PAGES_BYTES, MAX_REALM_FEED, MAX_RELEASE_BYTES, REALM_FEED, HostedLibrary,
    ZSTD, apply_delta, bundle_groups, delta_eligible, release_packages,
    validate_bundles, validate_deltas, validate_launcher_metadata, verified_payload, verify_envelope,
)
from hosted_realm import PUBLIC_REALM_FORMAT, HostedRealm
from launcher_update import launcher_package_name


def sign(payload, scratch, key):
    with tempfile.TemporaryDirectory(prefix='sign-', dir=scratch) as directory:
        body, signature = Path(directory) / 'payload', Path(directory) / 'signature'
        write_json(body, payload)
        subprocess.run(['/usr/bin/openssl', 'pkeyutl', '-sign', '-rawin', '-inkey', str(key),
                        '-in', str(body), '-out', str(signature)], check=True)
        return {'payload': base64.b64encode(body.read_bytes()).decode('ascii'),
                'signature': base64.b64encode(signature.read_bytes()).decode('ascii')}


def build_deltas(base, candidate, blobs, scratch, budget):
    """Build useful patches for one verified older export while keeping full target blobs."""
    base = base.resolve(strict=True)
    previous, _ = metadata(base)
    if (previous['target'] != candidate['target']
            or version_key(previous['version']) >= version_key(candidate['version'])):
        raise InstallError('Choose an older binary patch base for the same platform')
    if not ZSTD.is_file():
        raise InstallError('Install zstd to publish binary patches')
    old_files = {row['path']: row for row in previous['files']}
    entries = []
    for row in sorted(candidate['files'], key=lambda entry: (-entry['bytes'], entry['path'])):
        if len(entries) >= DELTA_LIMIT or budget <= 0:
            break
        old = old_files.get(row['path'])
        if not delta_eligible(old, row):
            continue
        source = base / 'payload' / row['path']
        if copy_file(source, None, old['bytes'], lambda _: None) != (old['bytes'], old['sha256']):
            raise InstallError(f'Binary patch base failed verification: {row["path"]}')
        with tempfile.TemporaryDirectory(prefix='delta-', dir=scratch) as directory:
            patch = Path(directory) / 'patch.zst'
            try:
                subprocess.run([ZSTD, '-q', '-T1', '-3', f'--patch-from={source}',
                                '-o', patch, '--', blobs / row['sha256']],
                               check=True, timeout=45, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                continue
            size = patch.stat().st_size
            if not 0 < size * 5 <= row['bytes'] * 4:
                continue
            with patch.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            destination = blobs / digest
            charged = 0 if destination.exists() else size
            if charged > budget:
                continue
            try:
                apply_delta(source, patch, Path(directory) / 'rebuilt', row, lambda _: None)
            except InstallError:
                continue
            if charged:
                patch.rename(destination)
                budget -= charged
            entries.append({'path': row['path'], 'base_sha256': old['sha256'],
                            'base_bytes': old['bytes'], 'target_sha256': row['sha256'],
                            'sha256': digest, 'bytes': size})
    return {'format': 'zstd-patch-v1', 'version': candidate['version'], 'entries': entries}


def build_bundles(manifest, blobs, scratch):
    entries = []
    for name, rows in sorted(bundle_groups(manifest).items(), reverse=True):
        path = scratch / f'{name}.zip'
        with ZipFile(path, 'w') as archive:
            for filename, row in sorted(rows.items()):
                member = ZipInfo(filename)
                member.compress_type = ZIP_DEFLATED
                member.file_size = row['bytes']
                with (blobs / row['sha256']).open('rb') as source, archive.open(member, 'w') as target:
                    shutil.copyfileobj(source, target)
        with path.open('rb') as archive:
            digest = hashlib.file_digest(archive, 'sha256').hexdigest()
        entries.append({'id': name, 'bytes': path.stat().st_size, 'sha256': digest})
        path.replace(blobs / digest)
    return {'format': BUNDLE_FORMAT, 'version': manifest['version'], 'entries': entries}


def stage(release, output, launcher_version, signing_key, retained=(), *, delta_base=None,
          live_mode=None, live_url=DEFAULT_URL, live_opener=None, expected_previous=None,
          release_notes=None, native_auth_bundle=None, bundle_initial_install=False, public_realm_profile=None,
          github_bundles=None):
    output = output.resolve()
    launcher_version = version(launcher_version)
    if output.exists():
        raise InstallError('Choose a new Pages artifact folder')
    external = github_bundles is not None
    if external and (retained or delta_base or github_bundles.exists()):
        raise InstallError('Use a fresh release archive folder without individual files or deltas')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.pages-', dir=output.parent) as temporary:
        scratch = Path(temporary)
        tree = scratch / 'pages'
        downloads = tree / 'downloads'
        blobs = downloads / 'blobs'
        blobs.mkdir(parents=True)
        # Keep large client files entirely out of Pages. The signed index
        # and launcher stay on Pages so existing installations can upgrade.
        inputs = scratch / 'inputs' if external else blobs
        inputs.mkdir(exist_ok=True)
        limit = MAX_RELEASE_BYTES if external else MAX_PAGES_BYTES
        used = 0
        manifest = None
        for candidate in (*retained, release):
            candidate = candidate.resolve(strict=True)
            manifest, total = metadata(candidate)
            if manifest['target'] != 'linux-x86_64' or total > limit:
                raise InstallError('Expected a Linux client export within the delivery size budget')
            for row in manifest['files']:
                destination = inputs / row['sha256']
                new = not destination.exists()
                if new:
                    used += row['bytes']
                    if used > limit:
                        raise InstallError('Retained packages exceed the Pages size budget')
                if copy_file(candidate / 'payload' / row['path'], destination if new else None,
                             row['bytes'], lambda _: None) != (row['bytes'], row['sha256']):
                    raise InstallError(f'Client export failed verification: {row["path"]}')

        root_key = scratch / 'public.der'
        subprocess.run(['/usr/bin/openssl', 'pkey', '-in', str(signing_key),
                        '-pubout', '-outform', 'DER', '-out', str(root_key)], check=True)
        channel = {'channel': CHANNEL, 'minimum_launcher': launcher_version, 'client': manifest,
                   'packages': release_packages(manifest['files'])}
        if external:
            channel['delivery'] = GITHUB_BUNDLES
        envelope = sign(channel, scratch, signing_key)
        verify_envelope(envelope, (root_key,))
        launcher = downloads / launcher_package_name(launcher_version)
        package(launcher, launcher_version, (root_key,), native_auth_bundle=native_auth_bundle)
        previous = None
        if live_mode is not None:
            live = HostedLibrary(live_url, (root_key,), opener=live_opener)
            previous = retain_previous(live, downloads, manifest, launcher_version,
                                       first_release=live_mode == 'first', expected_previous=expected_previous)
            news = next_archive(live, previous, launcher_version, manifest['version'], release_notes or {})
            news_path = downloads / NEWS_FILE
            write_json(news_path, sign(news, scratch, signing_key))
            if news_path.stat().st_size > NEWS_LIMIT:
                raise InstallError('The signed release news archive exceeds its size limit')
        shutil.copyfile(launcher, downloads / STABLE_LAUNCHER)
        sums = {}
        for installer in sorted(downloads.glob('theia-launcher_*.deb')):
            with installer.open('rb') as stream:
                sums[installer.name] = hashlib.file_digest(stream, 'sha256').hexdigest()
        (downloads / 'SHA256SUMS').write_text(''.join(f'{digest}  {name}\n' for name, digest in sums.items()),
                                            encoding='ascii')
        launcher_metadata = validate_launcher_metadata({'format': LAUNCHER_FORMAT, 'version': launcher_version,
                                                        'bytes': launcher.stat().st_size, 'sha256': sums[launcher.name]})
        write_json(downloads / LAUNCHER_FEED, sign(launcher_metadata, scratch, signing_key))
        (tree / '.nojekyll').touch()
        write_json(downloads / CHANNEL_FILE, envelope)
        if public_realm_profile is not None:
            profile = read_json(public_realm_profile.resolve(), MAX_REALM_FEED // 2)
            payload = {'format': PUBLIC_REALM_FORMAT, 'realm': profile}
            realm = HostedRealm.from_public(payload)
            if realm.client_version != manifest['version']:
                raise InstallError('The Theia realm profile must match the approved client version')
            files = [row['path'] for row in manifest['files']]
            for asset in realm.asset_paths:
                if not any(path == asset or path.startswith(asset + '/') for path in files):
                    raise InstallError(f'Public realm asset is missing from the approved client: {asset}')
            write_json(downloads / REALM_FEED, sign(payload, scratch, signing_key))
            if (downloads / REALM_FEED).stat().st_size > MAX_REALM_FEED:
                raise InstallError('The signed public realm profile exceeds its size limit')
        bundle_path = downloads / 'bundles' / f"{manifest['version']}.json"
        if external or (bundle_initial_install and not bundle_path.exists()):
            payload = build_bundles(manifest, inputs, scratch)
            validate_bundles(payload, manifest)
            bundle_path.parent.mkdir(exist_ok=True)
            if external:
                archives = scratch / 'archives'
                archives.mkdir()
                for row in payload['entries']:
                    if row['bytes'] >= 2 * 1024**3:
                        raise InstallError('Archive exceeds the GitHub Release asset size limit')
                    digest = row['sha256']
                    (inputs / digest).rename(archives / (digest + '.zip'))
                if bundle_path.exists():
                    if verified_payload(read_json(bundle_path, MAX_REALM_FEED), (root_key,)) != payload:
                        raise InstallError('Existing release archives must remain immutable')
                    bundle_path.unlink()
            write_json(bundle_path, sign(payload, scratch, signing_key))
        if delta_base is not None and (previous is None or previous['client'] != manifest):
            used = sum(path.stat().st_size for path in tree.rglob('*') if path.is_file())
            # Leave space for the signed sidecar even at the artifact limit.
            payload = build_deltas(delta_base, manifest, blobs, scratch, MAX_PAGES_BYTES - used - 512 * 1024)
            if payload['entries']:
                signed = sign(payload, scratch, signing_key)
                validate_deltas(verified_payload(signed, (root_key,)), manifest)
                (downloads / 'deltas').mkdir(exist_ok=True)
                write_json(downloads / 'deltas' / f"{manifest['version']}.json", signed)
        if sum(path.stat().st_size for path in tree.rglob('*') if path.is_file()) > MAX_PAGES_BYTES:
            raise InstallError('Pages artifact exceeds the size budget')
        if external:
            archives.rename(github_bundles)
        tree.rename(output)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('client_export', type=Path, help=f'Linux release folder containing {MANIFEST}')
    parser.add_argument('output', type=Path)
    parser.add_argument('--launcher-version', required=True)
    parser.add_argument('--signing-key', required=True, type=Path)
    parser.add_argument('--retain-client', action='append', default=[], type=Path)
    parser.add_argument('--delta-base', type=Path, help='Verified older client export to generate binary patches from')
    parser.add_argument('--live-mode', choices=('first', 'update'),
                        help='Check the public feed and retain the live release before publishing')
    parser.add_argument('--expected-previous', help='Exact live client version in update mode')
    parser.add_argument('--launcher-notes', default='', help='Reviewed launcher changes, one per line')
    parser.add_argument('--client-notes', default='', help='Reviewed client changes, one per line')
    parser.add_argument('--native-auth-bundle', type=Path)
    parser.add_argument('--bundle-initial-install', action='store_true')
    parser.add_argument('--github-bundles', type=Path, help='Write immutable GitHub Release archives outside Pages')
    parser.add_argument('--public-realm-profile', type=Path, help='Public Theia connection profile with a PEM certificate')
    args = parser.parse_args()
    try:
        print(stage(args.client_export, args.output, args.launcher_version, args.signing_key,
                    args.retain_client, delta_base=args.delta_base, live_mode=args.live_mode,
                    expected_previous=version(args.expected_previous) if args.expected_previous else None,
                    release_notes={'launcher': args.launcher_notes, 'client': args.client_notes},
                    native_auth_bundle=args.native_auth_bundle, bundle_initial_install=args.bundle_initial_install,
                    public_realm_profile=args.public_realm_profile, github_bundles=args.github_bundles))
    except (OSError, InstallError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'Could not stage the Pages downloads: {error}\n')


if __name__ == '__main__':
    main()
