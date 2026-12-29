import AppKit
import IOKit

struct Key: Hashable {
    let identity: String
    let label: String
    static func scan() -> [Key]? {
        var iterator: io_iterator_t = 0
        guard IOServiceGetMatchingServices(kIOMainPortDefault,
            IOServiceMatching("IOUSBHostDevice"), &iterator) == KERN_SUCCESS else { return nil }
        defer { IOObjectRelease(iterator) }
        var keys = [Key]()
        while true {
            let item = IOIteratorNext(iterator)
            if item == 0 { break }
            defer { IOObjectRelease(item) }
            func property(_ name: String) -> Any? {
                IORegistryEntryCreateCFProperty(item, name as CFString, kCFAllocatorDefault, 0)?.takeRetainedValue()
            }
            guard let vendor = property("idVendor") as? NSNumber,
                  let product = property("idProduct") as? NSNumber else { return nil }
            let model = String(format: "%04X:%04X", vendor.intValue, product.intValue)
            let serial = property("USB Serial Number") as? String ?? ""
            let name = property("USB Product Name") as? String ?? "USB"
            keys.append(Key(identity: model + "/" + serial,
                            label: name + " · " + model + (serial.isEmpty ? "" : " · …" + serial.suffix(4))))
        }
        return IOIteratorIsValid(iterator) != 0 ? keys : nil
    }
}

enum Presence: String {
    case yes = "1", no = "0", unknown = "?"
}

func presence(_ id: String, _ ids: [String]?) -> Presence {
    guard !id.isEmpty, let ids else { return .unknown }
    switch ids.filter({ $0 == id }).count {
    case 0: return .no
    case 1: return .yes
    default: return .unknown
    }
}

func packet(_ app: Presence, _ usb: Presence) -> String {
    "SWA1:" + app.rawValue + ":" + usb.rawValue
}

func destination(_ ip: String) -> sockaddr_in? {
    var addr = sockaddr_in()
    addr.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
    addr.sin_family = sa_family_t(AF_INET)
    addr.sin_port = UInt16(9031).bigEndian
    guard inet_pton(AF_INET, ip, &addr.sin_addr) == 1 else { return nil }
    let n = addr.sin_addr.s_addr.bigEndian
    #if AGENT_TEST
    if ip == "127.0.0.1" { return addr }
    #endif
    guard n >> 24 == 10 || n >> 20 == 0xac1 || n >> 16 == 0xc0a8 else { return nil }
    return addr
}

func sendStatus(_ text: String, to ip: String) -> Bool {
    guard var addr = destination(ip) else { return false }
    let fd = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP)
    guard fd >= 0 else { return false }
    defer { close(fd) }
    return withUnsafePointer(to: &addr) { p in
        p.withMemoryRebound(to: sockaddr.self, capacity: 1) { target in
            text.withCString {
                sendto(fd, $0, text.utf8.count, MSG_DONTWAIT, target,
                       socklen_t(MemoryLayout<sockaddr_in>.size)) == text.utf8.count
            }
        }
    }
}

// Local observations stay frequent. Repeat each change once to tolerate UDP loss.
struct Heartbeat {
    private var previous = ""
    private var last: TimeInterval = 0
    private var repeatChange = false

    mutating func update(_ app: Presence, _ key: Presence, interval: Int, history: [String:String]? = nil,
                         now: TimeInterval, send: (String) -> Bool) -> Bool? {
        let seconds = [2, 30, 60].contains(interval) ? interval : 30
        let text: String
        if let history {
            text = "SWA2:\(app.rawValue):\(key.rawValue):\(seconds):" + monitorJSON(history)
        } else {
            text = packet(app, key) + (seconds == 2 ? "" : ":\(seconds)")
        }
        let changed = text != previous
        guard changed || repeatChange || now - last >= Double(seconds) else { return nil }
        guard send(text) else { return false }
        previous = text
        repeatChange = changed && seconds > 2
        last = now
        return true
    }
}
