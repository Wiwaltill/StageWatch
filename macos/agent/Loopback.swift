// Only compiled by the integration test. No production device access.
import Foundation
@main
struct Loopback {
    static func main() {
        let pairing = Pairing()
        guard let code = readLine(), Pairing.valid(code) else { fatalError("Testcode fehlt") }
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
