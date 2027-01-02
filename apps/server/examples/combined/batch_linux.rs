//! Linux-only experiment copied into a disposable transport by profile_transport.py.
use std::net::{SocketAddr, UdpSocket};
use std::os::fd::AsRawFd;
const WIDTH: usize = 32;
#[derive(Default)]
struct Counts {
    calls: usize,
    packets: usize,
    fallback: usize,
    errors: usize,
    partial: usize,
}
impl Drop for Counts {
    fn drop(&mut self) {
        println!(
            "batch calls={} packets={} fallback={} errors={} partial={}",
            self.calls, self.packets, self.fallback, self.errors, self.partial
        );
    }
}
thread_local! { static COUNTS:std::cell::RefCell<Counts>=Default::default(); }
#[derive(Default)]
pub struct Batch {
    queue: Vec<(SocketAddr, Vec<u8>)>,
}
impl Batch {
    pub fn push(&mut self, socket: &UdpSocket, addr: SocketAddr, bytes: &[u8]) {
        // Netcode reuses its encryption buffer on the next packet.
        self.queue.push((addr, bytes.to_vec()));
        if self.queue.len() == WIDTH {
            self.flush(socket);
        }
    }
    pub fn flush(&mut self, socket: &UdpSocket) {
        if self.queue.is_empty() {
            return;
        }
        let n = self.queue.len();
        let mut addresses = Vec::with_capacity(n);
        let mut vectors = Vec::with_capacity(n);
        let mut messages = Vec::with_capacity(n);
        for (addr, data) in &mut self.queue {
            let SocketAddr::V4(a) = addr else { break };
            addresses.push(libc::sockaddr_in {
                sin_family: libc::AF_INET as _,
                sin_port: a.port().to_be(),
                sin_addr: libc::in_addr {
                    s_addr: u32::from_ne_bytes(a.ip().octets()),
                },
                sin_zero: [0; 8],
            });
            vectors.push(libc::iovec {
                iov_base: data.as_mut_ptr().cast(),
                iov_len: data.len(),
            });
        }
        for (a, v) in addresses.iter_mut().zip(&mut vectors) {
            // SAFETY: null pointers and zero lengths represent empty control data.
            let mut msg: libc::mmsghdr = unsafe { std::mem::zeroed() };
            msg.msg_hdr.msg_name = std::ptr::from_mut(a).cast();
            msg.msg_hdr.msg_namelen = size_of::<libc::sockaddr_in>() as _;
            msg.msg_hdr.msg_iov = v;
            msg.msg_hdr.msg_iovlen = 1;
            messages.push(msg);
        }
        let sent = if messages.len() == n {
            // SAFETY: all backing vectors are fully populated and remain alive,
            // unmoved and exclusively borrowed through this synchronous syscall.
            unsafe {
                libc::sendmmsg(
                    socket.as_raw_fd(),
                    messages.as_mut_ptr(),
                    n as _,
                    libc::MSG_DONTWAIT,
                )
            }
        } else {
            0
        };
        COUNTS.with_borrow_mut(|c| {
            c.calls += usize::from(messages.len() == n);
            c.packets += n;
            c.partial += usize::from(sent > 0 && (sent as usize) < n);
            // A partial result commits the prefix. Never duplicate those datagrams.
            for (addr, data) in self.queue.drain(..).skip(sent.max(0) as usize) {
                c.fallback += 1;
                if socket.send_to(&data, addr).is_err() {
                    c.errors += 1;
                }
            }
        });
    }
}

#[test]
fn multiple_destinations_and_partial_tail() {
    let bind = || UdpSocket::bind("127.0.0.1:0").unwrap();
    let socket = bind();
    let receivers = [bind(), bind(), bind()];
    let mut b = Batch::default();
    for i in 0..75u8 {
        b.push(
            &socket,
            receivers[i as usize % 3].local_addr().unwrap(),
            &[i; 300],
        );
    }
    b.flush(&socket);
    for (i, r) in receivers.iter().enumerate() {
        r.set_read_timeout(Some(std::time::Duration::from_secs(1)))
            .unwrap();
        for j in (i..75).step_by(3) {
            let mut data = [0; 301];
            assert_eq!(r.recv(&mut data).unwrap(), 300);
            assert_eq!(data[..300], [j as u8; 300]);
        }
    }
    COUNTS.with_borrow(|c| assert_eq!((c.calls, c.packets, c.fallback, c.errors), (3, 75, 0, 0)));
}

#[test]
fn partial_send_retries_only_unsent_suffix() {
    let tx = UdpSocket::bind("127.0.0.1:0").unwrap();
    let rx = UdpSocket::bind("127.0.0.1:0").unwrap();
    rx.set_read_timeout(Some(std::time::Duration::from_secs(1)))
        .unwrap();
    let valid = rx.local_addr().unwrap();
    let mut invalid = valid;
    invalid.set_port(0);
    let mut batch = Batch::default();
    batch.push(&tx, valid, &[1]);
    batch.push(&tx, invalid, &[2]);
    batch.push(&tx, valid, &[3]);
    batch.flush(&tx);
    let mut byte = [0];
    for expected in [1, 3] {
        assert_eq!(rx.recv(&mut byte).unwrap(), 1);
        assert_eq!(byte, [expected]);
    }
    COUNTS.with_borrow(|c| assert_eq!((c.partial, c.fallback, c.errors), (1, 2, 1)));
}
