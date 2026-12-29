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
