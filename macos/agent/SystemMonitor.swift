import Foundation

// Only fixed categories and MA timestamps cross the process/network boundary.
// The terminal replays history. A received line is never a live state assertion.
struct MAHistory {
    var values = [String:String]()
    private var buffer = Data()
    private var skipping = false
    private var jumps = 0

    mutating func feed(_ chunk: Data) {
        for byte in chunk {
            if byte == 10 {
                if !skipping { parse(String(decoding: buffer, as: UTF8.self)) }
                buffer.removeAll(keepingCapacity: true)
                skipping = false
            } else if buffer.count < 4096 {
                buffer.append(byte)
            } else {
                skipping = true
            }
        }
    }

    mutating func parse(_ raw: String) {
        let line = raw.replacingOccurrences(of: #"\x1B\[[0-9;]*m"#, with: "", options: .regularExpression)
            .trimmingCharacters(in: .whitespacesAndNewlines)
        if line == "Unconnected>" { self = MAHistory(); return }
        guard let match = line.firstMatch(of: /([0-9]{2})h([0-9]{2})m([0-9]{2})\.[0-9]{3}s\s+(\w+)\s+:\s*(.*)$/) else { return }
        let stamp = "\(match.1):\(match.2):\(match.3)"
        let task = String(match.4), text = String(match.5)
        values["monitor"] = "received"
        func event(_ value: String) -> String { stamp + " " + value }
        if task == "DBWorker", let m = text.firstMatch(of: /^detected change in session name .*=> \[([\w .()\-]{1,64});/) {
            values["session"] = event(String(m.1))
        } else if task == "MainTask", text.contains("logged into session") && text.hasPrefix("* user ") {
            values["login"] = event("in")
        } else if task == "MainTask", text.contains("left the session") && text.hasPrefix("* user ") {
            values["login"] = event("out")
        } else if ["DBWorker","App","MainTask"].contains(task),
                  let m = text.firstMatch(of: /^\*\s+New data status '(No show|Show loading|Show loaded|Show saving)'/) {
            values["show"] = event(String(m.1))
        } else if task == "MainTask", let m = text.firstMatch(of: /^Parameter count changed to ([0-9]{1,7})$/) {
            values["parameters"] = event(String(m.1))
        } else if task == "RT", text.contains("grandMA3 onPC DMX-key") {
            if text.hasPrefix("Module successfully connected:") {
                values["key"] = event(text.contains("key starter") ? "starter" : "connected")
            } else if text.hasPrefix("Module disconnected:") || text.hasPrefix("Module successfully disconnected:") {
                values["key"] = event("disconnected")
            }
        } else if task == "DMXProtocolReceiver",
                  let m = text.firstMatch(of: /^Timecode signal on Slot ([0-9]{1,3}) jumped:/) {
            jumps = min(999999, jumps + 1)
            values["jump"] = event("\(m.1) \(jumps)")
        }
        // No raw errors, paths, command text, keys or user names.
        if text.contains("LUA Syntax Error") || text.contains("LUA Runtime Error") {
            values["lua"] = event("error")
        } else if task.hasPrefix("Manet") && (text.contains("failed") ||
                    text.contains("without address") || text.contains("is down")) {
            values["network"] = event("error")
        } else if task == "DMXProtocolReceiver" && text.lowercased().contains("lost") {
            values["loss"] = event("lost")
        }
    }
}

final class SystemMonitor {
    private let lock = NSLock()
    private var history = MAHistory()
    private var process: Process?
    private var input: Pipe?
    private var output: Pipe?
    private var started = -100.0
    private var generation = 0
    private var failure = "waiting"

    private func start(_ host: String) {
        var address = in_addr()
        guard host.utf8.allSatisfy({ (48...57).contains($0) || $0 == 46 }),
              inet_pton(AF_INET, host, &address) == 1 else { return }
        let executable = URL(fileURLWithPath:
            "/Applications/grandMA3 Terminal 2.5.1.1.app/Contents/MacOS/app_terminal")
        let verify = Process()
        verify.executableURL = URL(fileURLWithPath: "/usr/bin/codesign")
        verify.arguments = ["--verify", "-R=anchor apple generic and certificate leaf[subject.OU] = G4WDL6P356 and identifier \"com.malighting.grandMA3onPC.app_terminal\"", executable.path]
        verify.standardError = FileHandle.nullDevice
        failure = "missing"
        do {
            try verify.run()
            verify.waitUntilExit()
            guard verify.terminationStatus == 0 else { return }
            failure = "waiting"
            let p = Process(), src = Pipe(), dst = Pipe()
            p.executableURL = executable
            p.currentDirectoryURL = executable.deletingLastPathComponent()
            p.standardInput = src
            p.standardOutput = dst
            p.standardError = FileHandle.nullDevice
            try p.run()
            process = p
            input = src
            output = dst
            let current = generation
            dst.fileHandleForReading.readabilityHandler = { [weak self] handle in
                let chunk = handle.availableData
                if chunk.isEmpty { handle.readabilityHandler = nil; return }
                guard let self else { return }
                self.lock.lock()
                defer { self.lock.unlock() }
                if self.generation == current { self.history.feed(chunk) }
            }
            try src.fileHandleForWriting.write(contentsOf: Data("sysmon \(host)\n".utf8))
        } catch { stop() }
    }

    func stop() {
        output?.fileHandleForReading.readabilityHandler = nil
        if let process, process.isRunning { process.interrupt() }
        process = nil
        input = nil
        output = nil
        lock.lock()
        generation += 1
        history = MAHistory()
        lock.unlock()
    }

    func snapshot(_ host: String) -> [String:String] {
        let now = ProcessInfo.processInfo.systemUptime
        if process?.isRunning == false { stop() }
        if process == nil && now - started >= 30 {
            started = now
            start(host)
        }
        lock.lock()
        let result = history.values
        lock.unlock()
        if result.isEmpty && process != nil && now - started > 15 { stop() }
        return result.isEmpty ? ["monitor": failure] : result
    }

    deinit { stop() }
}

func monitorJSON(_ values: [String:String]) -> String {
    guard let data = try? JSONSerialization.data(withJSONObject: values, options: [.sortedKeys]) else { return "{}" }
    return String(decoding: data, as: UTF8.self)
}
