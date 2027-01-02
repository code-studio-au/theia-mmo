"""Instrument a disposable copy of renet_netcode 2.0.0, never the Cargo registry."""
import shutil
import sys
from pathlib import Path

src, dest = map(Path, sys.argv[1:])
assert src.name == "renet_netcode-2.0.0"
shutil.copytree(src, dest)
p = dest / "src/server.rs"
s = p.read_text()
for i, expr in enumerate([
    "self.socket.recv_from(&mut self.buffer)",
    "self.netcode_server.process_packet(addr, &mut self.buffer[..len])",
    "handle_server_result(server_result, &self.socket, server)",
    "server.get_packets_to_send(client_id).unwrap()",
    "self.netcode_server.generate_payload_packet(client_id, &packet)",
    "self.socket.send_to(payload, addr)",
]):
    assert expr in s, expr
    s = s.replace(expr, f"{{ let _span = Span({i}, std::time::Instant::now()); {expr} }}")
s += """
// One server thread. Emit aggregate timings only when it exits.
#[derive(Default)]
struct Profile([(u64,u64);6]);
thread_local! { static PROFILE: std::cell::RefCell<Profile> = Default::default(); }
struct Span(usize,std::time::Instant);
impl Drop for Span {
    fn drop(&mut self) {
        let ns = self.1.elapsed().as_nanos() as u64;
        PROFILE.with(|p| {
            let mut profile = p.borrow_mut();
            let entry = &mut profile.0[self.0];
            entry.0 += 1;
            entry.1 += ns;
        });
    }
}
impl Drop for Profile {
    fn drop(&mut self) {
        for (name,(calls,ns)) in ["recv","netcode_in","renet_in","pack","encrypt","send"].into_iter().zip(self.0) {
            println!("transport_ns stage={} calls={} ns={}",name,calls,ns);
        }
    }
}
"""
p.write_text(s)

# Attribute occupancy to the actual receive side of ordered channel 1.
renet = dest.parent / "renet"
shutil.copytree(src.parent / "renet-2.0.0", renet)
p = renet / "src/remote_connection.rs"
s = p.read_text()
old = "let channel = ReceiveChannelReliable::new(channel_config.max_memory_usage_bytes, true);"
assert s.count(old) == 1
p.write_text(s.replace(old, old.replace("let channel", "let mut channel") +
    "\n channel.profile = channel_config.channel_id == 1;"))
p = renet / "src/channel/reliable.rs"
s = p.read_text()
s = s.replace("pub struct ReceiveChannelReliable {", """pub struct ReceiveChannelReliable {
    pub(crate) profile: bool,
    peak: usize, gap: u64, over: usize, failures: usize,
    blocked: Option<std::time::Instant>, longest: u128,""")
s = s.replace("slices: HashMap::new(),", """profile:false, peak:0, gap:0, over:0, failures:0, blocked:None, longest:0,
    slices: HashMap::new(),""", 1)
a, b = s.split("impl ReceiveChannelReliable {")
for size in ("message.len()", "message_len"):
    old = f"if self.memory_usage_bytes + {size} > self.max_memory_usage_bytes {{"
    assert old in b
    b = b.replace(old, f"""
        self.peak=self.peak.max(self.memory_usage_bytes+{size});
        self.over+=usize::from(self.memory_usage_bytes+{size}>8192);
        {old} self.failures+=1;""")
b = b.replace("entry.insert(message);", """
    self.gap=self.gap.max(message_id-self.oldest_pending_message_id);
    entry.insert(message);""")
b = b.replace("let message = self.messages.remove(&self.oldest_pending_message_id)?;", """
    let Some(message)=self.messages.remove(&self.oldest_pending_message_id) else {
        if !self.messages.is_empty() { self.blocked.get_or_insert_with(std::time::Instant::now); }
        return None;
    };
    if let Some(t)=self.blocked.take(){self.longest=self.longest.max(t.elapsed().as_millis());}
""")
p.write_text(a+"impl ReceiveChannelReliable {"+b+"""
impl Drop for ReceiveChannelReliable {
 fn drop(&mut self){
    if self.profile {
      println!("event_profile limit={} peak_requested={} ahead={} blocked_ms={} above_old={} failures={} delivered={}",
        self.max_memory_usage_bytes,self.peak,self.gap,self.longest.max(self.blocked.map_or(0,|t|t.elapsed().as_millis())),self.over,self.failures,self.oldest_pending_message_id);
    }
 }
}
""")

# Only the temporary Linux profiling crate links libc. No released dependency changes.
shutil.copyfile(Path(__file__).with_name("batch_linux.rs"), dest / "src/batch_linux.rs")
with (dest / "Cargo.toml").open("a") as f:
    f.write("""\n[target.'cfg(target_os = "linux")'.dependencies.libc]
version = "0.2"
""")
p = dest / "src/server.rs"
s = p.read_text()
start = "pub fn send_packets(&mut self, server: &mut RenetServer) {"
end = "\n    }\n}\n\nfn handle_server_result"
assert s.count(start) == s.count(end) == 1
s = s.replace(start, start + """
        #[cfg(target_os="linux")]
        let mut batch = {
            static ENABLE:std::sync::OnceLock<bool>=std::sync::OnceLock::new();
            ENABLE.get_or_init(||std::env::var("R17L_SENDMMSG").as_deref()==Ok("1"))
                .then(batch_linux::Batch::default)
        };""")
s = s.replace("Ok((addr, payload)) => {", """Ok((addr, payload)) => {
                        #[cfg(target_os="linux")]
                        if let Some(b)=batch.as_mut(){
                            let _span=Span(5,std::time::Instant::now());
                            b.push(&self.socket,addr,payload);
                            continue;
                        }""")
s = s.replace(end, """
        #[cfg(target_os="linux")]
        if let Some(b)=batch.as_mut(){
            let _span=Span(5,std::time::Instant::now());
            b.flush(&self.socket);
        }""" + end)
p.write_text(s + '\n#[cfg(target_os="linux")] #[path="batch_linux.rs"] mod batch_linux;\n')

with (renet / "src/channel/reliable.rs").open("a") as f:
    f.write("""
#[test]
fn ordered_event_gap_recovery() {
    let mut old=ReceiveChannelReliable::new(8192,true);
    let mut new=ReceiveChannelReliable::new(32768,true);
    for i in 1..=16 {
        let data=Bytes::from(vec![i as u8;1024]);
        assert_eq!(old.process_message(data.clone(),i).is_ok(),i<=8);
        new.process_message(data,i).unwrap();
        assert!(new.receive_message().is_none());
    }
    new.process_message(Bytes::from(vec![0;1024]),0).unwrap();
    for i in 0..=16 { assert_eq!(new.receive_message().unwrap()[0],i); }
    assert!(new.receive_message().is_none());
    assert_eq!(new.memory_usage_bytes,0);
    assert_eq!(new.peak,17*1024);
    for i in 18..50 {new.process_message(Bytes::from(vec![0;1024]),i).unwrap();}
    assert!(new.process_message(Bytes::from(vec![0;1024]),50).is_err());
    assert_eq!(new.failures,1);
}
""")
