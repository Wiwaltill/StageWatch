// Only compiled by the integration test. No production device access.
import Foundation
@main
struct Loopback {
    static func main() {
        let pairing = Pairing()
        guard let line = readLine(), let port = UInt16(line) else { fatalError("Testport fehlt") }
        var result: String?
        var finished = false
        let session = Enrollment(ip: "127.0.0.1", port: port, compare: { code in
            precondition(code.count == 5)
            FileHandle.standardOutput.write(Data((code + "\n").utf8))
        }, finish: { value in result = value; finished = true })!
        session.start()
        let deadline = Date().addingTimeInterval(10)
        while !finished && Date() < deadline {
            RunLoop.main.run(until: Date().addingTimeInterval(0.01))
            session.approve()
        }
        guard let code = result, Pairing.valid(code) else { fatalError("Vergleich fehlgeschlagen") }
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        let file = folder.appendingPathComponent("pairing")
        defer { try? FileManager.default.removeItem(at: folder) }
        try! Pairing(file: file).set(code)
        precondition(Pairing(file: file).code == code)
        try! pairing.set(code)
        for _ in 0..<500 {
            if pairing.poll()?.0 == "127.0.0.1" { break }
            usleep(10000)
        }
        precondition(pairing.poll()?.0 == "127.0.0.1")
        let channel = WakeChannel()
        var clock = Heartbeat()
        precondition(clock.update(.yes, .no, interval: 30, history: ["monitor":"received", "parameters":"12:34:56 1024"], now: 0,
                                  metrics: { MacSampler().sample(pid: nil) }, send: { channel.transmit($0, to: "127.0.0.1", status: "off") }) == true)
        for _ in 0..<100 {
            if let demand = channel.poll() { precondition(demand); return }
            usleep(10000)
        }
        fatalError("Wachbedarf fehlt")
    }
}
