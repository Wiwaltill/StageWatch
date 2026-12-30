import Foundation
import CryptoKit

// Discovery only. No status, device data or shared secret in broadcast packets.
final class Pairing {
    private var fd: Int32 = -1
    private var pending: (String, UInt16, TimeInterval)?
    private var confirmed: (String, String, TimeInterval)?
    private(set) var error = false
    private(set) var code = ""
    private let file: URL?

    init(file: URL? = nil) {
        self.file = file
        if let file, let saved = try? String(contentsOf: file, encoding: .utf8), Self.valid(saved) {
            code = saved
        }
    }

    static func valid(_ value: String) -> Bool {
        value.utf8.count == 32 && value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
    }

    func set(_ value: String) throws {
        if let file {
            try FileManager.default.createDirectory(at: file.deletingLastPathComponent(),
                withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
            if value.isEmpty {
                if FileManager.default.fileExists(atPath: file.path) { try FileManager.default.removeItem(at: file) }
            } else {
                try Data(value.utf8).write(to: file, options: .atomic)
                try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: file.path)
            }
        }
        reset()
        code = value
    }

    func reset() {
        if fd >= 0 { Darwin.close(fd) }
        fd = -1
        pending = nil
        confirmed = nil
        error = false
    }
    deinit { reset() }

    private func openSocket() -> Bool {
        if fd >= 0 { return true }
        let sock = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP)
        guard sock >= 0 else { return false }
        var a = sockaddr_in()
        a.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
        a.sin_family = sa_family_t(AF_INET)
        a.sin_port = UInt16(9032).bigEndian
        #if AGENT_TEST
        a.sin_addr.s_addr = inet_addr("127.0.0.1")
        #endif
        let rc = withUnsafePointer(to: &a) { p in
            p.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                Darwin.bind(sock, $0, socklen_t(MemoryLayout<sockaddr_in>.size))
            }
        }
        if rc != 0 { Darwin.close(sock); return false }
        fd = sock
        return true
    }

    private func localAddress(_ server: String) -> String? {
        guard var addr = destination(server) else { return nil }
        let sock = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP)
        guard sock >= 0 else { return nil }
        defer { Darwin.close(sock) }
        var size = socklen_t(MemoryLayout<sockaddr_in>.size)
        let rc = withUnsafeMutablePointer(to: &addr) { p in
            p.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                Darwin.connect(sock, $0, size) == 0 && getsockname(sock, $0, &size) == 0
            }
        }
        guard rc else { return nil }
        let local = String(cString: inet_ntoa(addr.sin_addr))
        return destination(local) != nil ? local : nil
    }

    private func bytes(_ text: String) -> [UInt8] {
        let data = Array(text.utf8)
        return stride(from: 0, to: data.count, by: 2).compactMap {
            UInt8(String(decoding: data[$0..<$0+2], as: UTF8.self), radix: 16)
        }
    }

    func poll() -> (String, String)? {
        guard Self.valid(code) else { return nil }
        error = !openSocket()
        guard !error else { return nil }
        let key = SymmetricKey(data: Data(bytes(code)))
        let now = ProcessInfo.processInfo.systemUptime
        for _ in 0..<32 {
            var peer = sockaddr_in()
            var size = socklen_t(MemoryLayout<sockaddr_in>.size)
            var buffer = [UInt8](repeating: 0, count: 256)
            let count = withUnsafeMutablePointer(to: &peer) { p in
                p.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                    recvfrom(fd, &buffer, 256, MSG_DONTWAIT, $0, &size)
                }
            }
            if count < 0 { break }
            guard count < 256, let text = String(bytes: buffer.prefix(count), encoding: .ascii),
                  let colon = text.lastIndex(of: ":") else { continue }
            let body = String(text[..<colon])
            let tag = String(text[text.index(after: colon)...])
            guard tag.utf8.count == 64,
                  HMAC<SHA256>.isValidAuthenticationCode(bytes(tag), authenticating: Data(body.utf8), using: key)
            else { continue }
            let server = String(cString: inet_ntoa(peer.sin_addr))
            guard let local = localAddress(server) else { continue }
            let fields = body.components(separatedBy: ":")
            if fields.count == 3, fields[0] == "SWD6", fields[1] == server, Self.valid(fields[2]) {
                let nonce = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
                let proof = "\(server):\(fields[2]):\(local):\(nonce)"
                let response = "SWA6:" + proof
                let digest = HMAC<SHA256>.authenticationCode(for: Data(response.utf8), using: key)
                let packet = response + ":" + digest.map { String(format: "%02x", $0) }.joined()
                pending = ("SWC6:" + proof, peer.sin_port, now)
                _ = withUnsafePointer(to: &peer) { p in
                    p.withMemoryRebound(to: sockaddr.self, capacity: 1) { dest in
                        packet.withCString { sendto(fd, $0, packet.utf8.count, MSG_DONTWAIT, dest, size) }
                    }
                }
            } else if let proof = pending, body == proof.0, peer.sin_port == proof.1,
                      fields[1] == server, fields[3] == local, now - proof.2 < 8 {
                confirmed = (server, local, now)
                pending = nil
            }
        }
        guard let (server, local, time) = confirmed, now - time < 12,
              localAddress(server) == local else { return nil }
        return (server, local)
    }
}
