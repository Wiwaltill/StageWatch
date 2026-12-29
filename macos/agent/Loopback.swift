// Only compiled by the integration test. No production device access.
@main
struct Loopback {
    static func main() {
        precondition(sendStatus(packet(.yes, .no), to: "127.0.0.1"))
    }
}
