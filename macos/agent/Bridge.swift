// For earlier agents. End the diagnostic reader when the server closes stdin.
import Foundation

@main
struct Bridge {
    static func main() {
        guard CommandLine.arguments.count == 2 else { return }
        let monitor = SystemMonitor()
        var last = ""
        signal(SIGPIPE, SIG_IGN)
        var fd = pollfd(fd: STDIN_FILENO, events: Int16(POLLIN), revents: 0)
        while poll(&fd, 1, 500) == 0 {
            let text = monitorJSON(monitor.snapshot(CommandLine.arguments[1]))
            if text != last {
                do { try FileHandle.standardOutput.write(contentsOf: Data((text + "\n").utf8)) }
                catch { break }
                last = text
            }
        }
        monitor.stop()
    }
}
