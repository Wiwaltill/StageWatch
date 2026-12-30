import Foundation
import CryptoKit
import Network

/// New pairings only. The saved 0.6 discovery secret stays in Pairing.
final class Enrollment {
    private static let context = Data("StageWatch Light 0.7".utf8)
    private let connection: NWConnection
    private let secret = Curve25519.KeyAgreement.PrivateKey()
    private var material: Data?
    private var closed = false
    private var confirmed = false
    private let compare: (String) -> Void
    private let finish: (String?) -> Void

    init?(ip: String, port: UInt16 = 9032, compare: @escaping (String) -> Void,
          finish: @escaping (String?) -> Void) {
        guard destination(ip) != nil, let address = IPv4Address(ip),
              let service = NWEndpoint.Port(rawValue: port) else { return nil }
        connection = NWConnection(host: .ipv4(address), port: service, using: .tcp)
        self.compare = compare
        self.finish = finish
    }

    func start() {
        connection.stateUpdateHandler = { [weak self] state in
            if case .failed = state { self?.end(nil) }
        }
        connection.start(queue: .main)
        DispatchQueue.main.asyncAfter(deadline: .now() + 120) { [weak self] in self?.end(nil) }
        read { [weak self] commitment in
            guard let self else { return }
            let own = self.secret.publicKey.rawRepresentation
            self.send(own)
            self.read { [weak self] other in
                guard let self,
                      Data(SHA256.hash(data: Self.context + other)) == commitment,
                      let peer = try? Curve25519.KeyAgreement.PublicKey(rawRepresentation: other),
                      let shared = try? self.secret.sharedSecretFromKeyAgreement(with: peer)
                else { self?.end(nil); return }
                let key = shared.hkdfDerivedSymmetricKey(using: SHA256.self, salt: other + own,
                    sharedInfo: Self.context, outputByteCount: 53)
                let data = key.withUnsafeBytes { Data($0) }
                self.material = data
                let alphabet = Array("23456789ABCDEFGHJKLMNPQRSTUVWXYZ")
                self.compare(String(data.suffix(5).map { alphabet[Int($0 & 31)] }))
                self.read { [weak self] proof in
                    guard let self, self.confirmed,
                          HMAC<SHA256>.isValidAuthenticationCode(proof, authenticating: Data("server".utf8),
                              using: SymmetricKey(data: data[16..<48]))
                    else { self?.end(nil); return }
                    self.end(data.prefix(16).map { String(format: "%02x", $0) }.joined())
                }
            }
        }
    }

    func approve() {
        guard !closed, !confirmed, let data = material else { return }
        confirmed = true
        send(Data(HMAC<SHA256>.authenticationCode(for: Data("agent".utf8),
            using: SymmetricKey(data: data[16..<48]))))
    }

    private func send(_ data: Data) {
        connection.send(content: data, completion: .contentProcessed { [weak self] error in
            if error != nil { self?.end(nil) }
        })
    }

    private func read(_ receive: @escaping (Data) -> Void) {
        connection.receive(minimumIncompleteLength: 32, maximumLength: 32) { [weak self] data, _, _, error in
            guard let self, !self.closed else { return }
            guard let data, data.count == 32, error == nil else { self.end(nil); return }
            receive(data)
        }
    }

    func end(_ value: String?) {
        guard !closed else { return }
        closed = true
        connection.cancel()
        material = nil
        finish(value)
    }
}
