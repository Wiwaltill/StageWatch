// Only compiled by the integration test. No production device access.
@main
struct Loopback {
    static func main() {
        var clock = Heartbeat()
        precondition(clock.update(.yes, .no, interval: 30, history: ["monitor":"received", "parameters":"12:34:56 1024"], now: 0,
                                  metrics: { MacSampler().sample(pid: nil) }, send: { sendStatus($0, to: "127.0.0.1") }) == true)
    }
}
