import Foundation

@main
struct Test {
    static func main() {
        precondition(presence("", []) == .unknown)
        precondition(presence("A", nil) == .unknown)
        precondition(presence("A", ["A","A"]) == .unknown)
        precondition(presence("A", ["B"]) == .no)
        precondition(presence("A", ["A"]) == .yes)
        precondition(destination("10.0.0.2") != nil)
        precondition(destination("224.0.0.1") == nil)
        precondition(destination("8.8.8.8") == nil)
        precondition(packet(.yes, .unknown) == "SWA1:1:?")
        var heartbeat = Heartbeat()
        var reads = 0
        for second in stride(from: 0, through: 32, by: 2) {
            _ = heartbeat.update(.yes, .yes, interval: 30, history: ["monitor":"off"],
                now: Double(second), metrics: { reads += 1; return ["cpu":reads] },
                send: { $0.hasPrefix("SWA3:") && $0.utf8.count <= 1400 })
        }
        precondition(reads == 3)
        let sampler = MacSampler()
        let first = sampler.sample(pid: getpid())
        precondition(first["cpu"] == nil && first["appCpu"] == nil)
        precondition(first["appRam"] != nil && first["available"] != nil)
        Thread.sleep(forTimeInterval: 0.2)
        let next = sampler.sample(pid: getpid())
        precondition(next["cpu"] != nil && next["appCpu"] != nil)
        precondition(sampler.sample(pid: nil)["appRam"] == nil)
        var ma = MAHistory()
        let messages = """
        12h02m28.709s DBWorker : detected change in session name ([; 0] => [Test-FOH; 0])
        12h02m28.794s DBWorker : *  New data status 'Show loaded'
        12h03m22.677s MainTask : Parameter count changed to 1024
        12h03m23.290s MainTask : * user 2 logged into session ****
        12h13m17.971s MainTask : * user 2 left the session ****
        12h14m05.333s RT : Module successfully connected: grandMA3 onPC DMX-key starter (Count: 4)
        12h16m01.012s DMXProtocolReceiver : Timecode signal on Slot 1 jumped:  0 ->  241764
        12h16m02.012s DBWorker : LUA Syntax Error SECRET
        12h16m03.012s ManetSend : Warning : Sending multicast (Admin) data without address.
        """
        for byte in (messages + "\n").utf8 { ma.feed(Data([byte])) }
        precondition(ma.values["parameters"] == "12:03:22 1024")
        precondition(ma.values["session"] == "12:02:28 Test-FOH")
        precondition(ma.values["login"] == "12:13:17 out")
        precondition(ma.values["show"] == "12:02:28 Show loaded")
        precondition(ma.values["key"] == "12:14:05 starter")
        precondition(ma.values["jump"] == "12:16:01 1 1")
        precondition(ma.values["network"] != nil && ma.values["lua"] != nil)
        precondition(!monitorJSON(ma.values).contains("SECRET"))
        var clock = Heartbeat()
        var sent = [String]()
        func check(_ t: Double, _ app: Presence = .yes, _ sec: Int = 30) -> Bool? {
            clock.update(app, .no, interval: sec, now: t) { sent.append($0); return true }
        }
        precondition(check(0) == true && sent.last == "SWA1:1:0:30")
        precondition(check(2) == true && check(28) == nil && check(32) == true)
        precondition(check(34, .no) == true && sent.last == "SWA1:0:0:30")
        precondition(check(36, .no, 60) == true && check(38, .no, 60) == true)
        precondition(check(96, .no, 60) == nil && check(98, .no, 60) == true)
        precondition(check(100, .yes, 2) == true && sent.last == "SWA1:1:0")
        if CommandLine.arguments.contains("--loopback") {
            var addr = sockaddr_in()
            addr.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
            addr.sin_family = sa_family_t(AF_INET)
            addr.sin_addr.s_addr = inet_addr("127.0.0.1")
            addr.sin_port = UInt16(9031).bigEndian
            let fd = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP)
            defer { close(fd) }
            let rc = withUnsafePointer(to: &addr) {
                $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                    bind(fd, $0, socklen_t(MemoryLayout<sockaddr_in>.size))
                }
            }
            precondition(rc == 0)
            precondition(sendStatus(packet(.yes, .no), to: "127.0.0.1"))
            var bytes = [UInt8](repeating: 0, count: 32)
            var ready = pollfd(fd: fd, events: Int16(POLLIN), revents: 0)
            precondition(poll(&ready, 1, 1000) == 1)
            let n = recv(fd, &bytes, 32, MSG_DONTWAIT)
            precondition(n == 8 && String(decoding: bytes.prefix(n), as: UTF8.self) == "SWA1:1:0")
        }
    }
}
