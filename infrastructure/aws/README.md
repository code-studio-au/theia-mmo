# Theia AWS development host

This is the first P5-23 hosting slice. It defines one Ubuntu 24.04 LTS AMD64
`c6a.large` in Sydney. It has an encrypted 40 GiB gp3 root volume, an Elastic
IPv4 address and a dedicated subnet, security group and instance role. There
are no inbound rules. Use Systems Manager after the instance registers with
the agent included in the Canonical AWS image. The host has outbound HTTPS.
Use HTTPS package sources for host preparation.

## Hosted development authentication

Synthesize the bootstrapless `TheiaDevelopmentCognito` stack to provision
managed browser login. The pool permits administrator-created accounts. The
public launcher client uses authorization code with PKCE and the registered
desktop callback. Add enrolled testers to `theia-testers`. The game server
verifies the access token's signature, issuer, client, expiry, group and scope.

Use the existing Cognito pool to create tester invitations with an email address.
Its invitation message points to `https://theiaonline.com/account/`. Testers use
that page to change their temporary password and verify their recovery email.
They can also enable time-based authenticator codes. Add approved accounts to
`theia-testers` in Cognito. The page uses the `PoolId` and `WebsiteAccountClientId`
stack outputs as the GitHub Pages variables `THEIA_ACCOUNT_POOL_ID` and
`THEIA_ACCOUNT_CLIENT_ID` in `theia-website`. The website client uses SRP and has
no play scope. Existing testers can verify a recovery email on the same page.

```sh
npm exec -- cdk synth --app 'node bin/theia-cognito.ts' \
  --no-lookups --output cdk.out/cognito --quiet
npm exec -- cdk synth --app 'node bin/theia-realm-ingress.ts' \
  --no-lookups --output cdk.out/realm-ingress --quiet
```

The approved `TheiaDevelopmentRealmIngress` stack adds TCP 80, TCP 443 and UDP 5000
to the game's security group after the host TLS and admission checks pass.
Removing the ingress stack closes tester access. Store the CA signing key and
tester credentials privately. The launcher configuration carries the CA certificate.

For the website roster, point `api.theiaonline.com` at the host's Elastic IP.
Install `nginx/theia-account-acme.conf` on the host and create
`/var/lib/theia-account-acme` as the Certbot webroot. Port 80 serves only ACME
challenge files. Obtain the certificate with Certbot's webroot authenticator
before installing `nginx/theia-account-api.conf`. Keep the existing launcher IP
virtual host as the default on port 443 so connections without SNI receive its
certificate. Check the Nginx configuration before each reload. Install the
`systemd/certbot.timer.d/theia-realm.conf`
drop-in, enable the Certbot timer, and reload Nginx on successful renewals.
The timer checks on boot so a short playtest session can renew a certificate.

### Native launcher authentication

Native SRP on the existing launcher app client is opt-in. The Cognito
Essentials pool uses a V2 pre-token trigger to add `theia-development/play` to
native access tokens for the designated app client and `theia-testers` group.
Deploy the helper separately so its invoke permission exists before updating
the pool. Use the existing pool and app client IDs from the Cognito stack
outputs. Check the CloudFormation change set retains the current pool, app
client and managed login domain before applying it.

```sh
npm exec -- cdk synth --app 'node bin/theia-cognito-native.ts' \
  --no-lookups --output cdk.out/cognito-native --quiet
npm exec -- cdk synth --app 'node bin/theia-cognito.ts' \
  --no-lookups --output cdk.out/cognito --quiet
```

1. Deploy `TheiaDevelopmentNativeSignIn` in the existing Sydney AWS account,
   passing `ExistingPoolId` and `ExistingLauncherClientId`.
2. Update `TheiaDevelopmentCognito` with the helper stack's `NativePlayScopeArn`
   output, reusing the existing `DomainPrefix` parameter value.
3. Enable `native_sign_in` in the tester's [realm configuration](../../docs/operations/GAME_LAUNCHER.md#native-cognito-sign-in).

For AWS rollback, update `TheiaDevelopmentCognito` with an explicitly empty
`NativePlayScopeArn` before removing the helper stack. A missing override on a
stack update may reuse the previous parameter value.

The stack enables termination protection on the stack and on the instance.
The root volume survives stop/start and is retained on instance termination.
A replacement instance starts with a new root volume. Take and verify a
PostgreSQL dump before a replacement or schema change, then use an explicit
restore. A retained volume keeps accruing storage charges until it is removed.
The Elastic IP also incurs charges while the host is stopped. The host has
two non-burstable x86 vCPUs and uses the realm controller's idle power-off
to limit compute time. Measure tick latency during a two-player playtest.

This stack prepares the host for Systems Manager. PostgreSQL installation,
the game systemd unit, release deployment, Cognito and the wake/idle controller
are separate steps. The game and account endpoints remain closed until remote
admission and TLS have been qualified.

## Validate field homes and patrols once per server build

For a schema 4 world with individual patrols, run the release server on the
trusted build machine against a fresh copy of the server package. The command
needs the same `world`, `population.json`, field homes, zone and navigation
tiles as the authority. It opens no game ports and needs no database.

```sh
cargo build --release --locked -p theia-server
strip --strip-all --remove-section=.debug_gdb_scripts --remove-section=.comment \
  -o "$PACKAGE/theia-server" target/release/theia-server
"$PACKAGE/theia-server" --prepare-field-routes "$PACKAGE"
sha256sum "$PACKAGE/theia-server" "$PACKAGE/field-routes.bin"
```

The command checks every field home's navigation, collision support and spacing,
validates the patrols, and records the exact checked positions and excursions
in `field-routes.bin` beside `population.json`. It binds them to the SHA-256
of the executable that performed the checks and prints
`THEIA_FIELD_ROUTES_SHA256`. Record the printed value independently in the
deployment configuration. Install the file read-only for the game service.
Use a systemd service drop-in with `Environment=THEIA_FIELD_ROUTES_SHA256=<digest>`
from the trusted build. Never take this pin from the incoming map or a client.

On boot, the server verifies the pin, executable, and population input and
route identities. It verifies navigation tiles and builds the live query and
collision patches. The startup log `reused_validated_field_homes` records
the number of field homes restored without repeating the per-home geometry,
navigation or spacing checks. Authored camps, fixed patrol paths, the primary
spawn and escorts still go through their normal preparation. A bad pin,
changed input, missing dependency or inconsistent route aborts startup before
admission. Older patrol caches still run the live field home checks. Without
the environment variable the server computes all homes and routes itself.
Run preparation after the final binary is built and stripped. Regenerate the
file and pin whenever the binary or inputs change. Roll back the pin with its
matching server package.

Before switching the active release, check the reported world identity against
the exported client and time startup on the realm instance. Allow for instance
boot time within the launcher's initial 300-second wake window.

## Validate the template

With Node 26:

```sh
cd infrastructure/aws
npm ci --ignore-scripts
npm run check
npm test
npm run synth -- --quiet
```

The synthesized template is `cdk.out/TheiaDevelopmentHost.template.json`.
Synthesis runs with context lookups disabled and needs no AWS session. GitHub
Actions runs the same validation for infrastructure changes.

## Read-only Sydney preflight

```sh
aws sts get-caller-identity --region ap-southeast-2
aws cloudformation describe-stacks --stack-name CDKToolkit --region ap-southeast-2 --query 'Stacks[0].Outputs'
aws ssm get-parameter --region ap-southeast-2 --name /cdk-bootstrap/hnb659fds/version --query Parameter.Value
aws ssm get-parameter --region ap-southeast-2 \
  --name /aws/service/canonical/ubuntu/server/noble/stable/current/amd64/hvm/ebs-gp3/ami-id \
  --query Parameter.Value
aws ec2 describe-instance-type-offerings --region ap-southeast-2 \
  --location-type availability-zone --filters Name=instance-type,Values=c6a.large
aws cloudformation validate-template --region ap-southeast-2 \
  --template-body file://cdk.out/TheiaDevelopmentHost.template.json
```

Verify the AMI with `describe-images --owners 099720109477`, including AMD64,
EBS and root mapping `/dev/sda1`. Pass the reviewed image ID and availability
zone as parameters so ordinary stack updates preserve the selected image and
zone. The default CDK synthesizer targets the existing `hnb659fds` bootstrap.
Review the execution roles and bucket settings before deploying. Keep any change
to shared bootstrap resources under separate review.

Read-only preflight on 24 November 2026 found CDKToolkit v32, a private
KMS-encrypted bootstrap bucket, and the Canonical image
`ami-048c1a9eb63a67eed` (Ubuntu Noble AMD64, `/dev/sda1`). All three Sydney
availability zones offered `t3a.medium`. CloudFormation validated the template
and the template-only diff showed a new stack. The existing CloudFormation
execution role has `AdministratorAccess`; review the deployment identity and
scope before granting an automated workflow access to it.

The separate `TheiaDeploymentIdentity` stack defines two roles under
`/theia/`. `TheiaDevelopmentDeployer` can prepare and execute changes to
`TheiaDevelopmentHost` and pass only `TheiaDevelopmentExecution`. The deployer
trusts GitHub OIDC for this repository's `theia-infrastructure` environment.
The trust condition uses GitHub's immutable owner and repository IDs. That
environment permits `main` and requires the owner's approval. The
execution role trusts CloudFormation and scopes writes to project-tagged host
resources, the reviewed AMI, Theia's runtime role and the named budget. It
cannot grant public ingress or attach a different policy to the runtime role.
The host CDK app uses the dedicated roles while retaining the existing Sydney
bootstrap. The shared bootstrap's roles and trust remain independent.

To review an IAM change separately from host resources, synthesize the
identity stack from this directory:

```sh
npm exec -- cdk synth --app 'node bin/theia-deployment-identity.ts' \
  --no-lookups --output cdk.out/identity --quiet
```

The identity stack has exactly two IAM resources. Its `ReviewedAmiId` must
match the host's approved `UbuntuAmiId`. Review IAM changes and role simulation
separately from the host's first live deployment. The protected environment
and role are ready for an approved deployment workflow. The host still needs
an actual CloudFormation deployment to qualify the complete provisioning path.

The identity stack was created on 24 November 2026 with termination
protection. The AWS policy simulator allowed the Theia change set and the
dedicated role pass, and denied the corresponding Projex change set, the
shared administrator role pass, changes to Projex-tagged resources, public
security-group ingress and attaching AdministratorAccess to the runtime role.
This validates the tested permissions separately from GitHub token exchange
and host provisioning.

The manual **Theia development host** workflow runs on `main` and uses the
protected `theia-infrastructure` environment. Configure its
`THEIA_AWS_ACCOUNT_ID` variable and `THEIA_BUDGET_ALERT_EMAIL` secret. Run it in
`verify` mode first. This mode checks the actual GitHub OIDC caller and asks
CloudFormation to validate the synthesized host template. It creates no AWS
resources. For the approved first deployment, dispatch `deploy` with the
reviewed AMI, zone and budget. After the same checks it submits the inline
CDK template to CloudFormation using the dedicated execution role. The
workflow fails if the stack already exists, so routine updates require a
separate review path.

For an instance-type update, synthesize the host and deployment identity
templates and preserve the existing stack parameters. Review the host change
set for an in-place change to the EC2 instance and retain the current AMI,
network interface, and root volume. After the resize, verify a cold start,
player admission, and idle stop from that same instance.

## Review before provisioning

The stack requires explicit `UbuntuAmiId`, `HostAvailabilityZone`,
`MonthlyBudgetUsd` and `BudgetAlertEmail` parameters. Activate `Project` as an
AWS cost allocation tag when it becomes available and verify the filtered
budget receives the `TheiaMMO` charges. The preflight found no `Project` billing
tag record. Alerts at 50%, 80% and 100% are notifications. Until tagged charges
appear, check account billing directly.

The reviewed parameters are stored locally in `parameters.local.json`, which
Git ignores. The proposal uses one subnet in Sydney `ap-southeast-2a`
(`apse2-az1`) and a US$30 monthly budget. The thresholds are US$15, US$24 and
US$30. Changing the subnet's AZ later replaces the subnet and its host, so
keep the selected zone stable and verify a database restore before moving.

The 24 November 2026 Sydney on-demand rates were US$0.0475 per compute hour,
US$0.096 per gp3 GB-month and US$0.005 per IPv4 address-hour. At 730 hours per
month the disk and address cost about US$7.49 even with the instance stopped.
At 100 running hours the total is about US$12.24, or US$42.17 if left running
the full month. These estimates exclude traffic, taxes and later services.
The CDK stack should use the selected parameters from the approved review.

Use `npx cdk diff --method=template` for a template-only plan after confirming
the logged-in account. Deployment requires explicit approval. After the first
approved deployment, verify Systems Manager connectivity and encrypted
storage before installing any game runtime. Apply the local rehearsal's
`KillSignal=SIGINT` and bounded stop timeout to the game service, then verify
graceful flush via `systemctl stop` before exercising stop/start of the EC2
instance itself.
