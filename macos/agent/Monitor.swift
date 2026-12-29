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
                         now: TimeInterval, metrics: (() -> [String: Any])? = nil, send: (String) -> Bool) -> Bool? {
        let seconds = [2, 30, 60].contains(interval) ? interval : 30
        let text: String
        if let history {
            text = "SWA2:\(app.rawValue):\(key.rawValue):\(seconds):" + monitorJSON(history)
        } else {
            text = packet(app, key) + (seconds == 2 ? "" : ":\(seconds)")
        }
        let changed = text != previous
        guard changed || repeatChange || now - last >= Double(seconds) else { return nil }
        var payload = text
        if history != nil, let metrics,
           let data = try? JSONSerialization.data(withJSONObject: metrics()) {
            let extended = "SWA3" + text.dropFirst(4) + "\n" + String(decoding: data, as: UTF8.self)
            if extended.utf8.count <= 1400 { payload = extended }
        }
        guard send(payload) else { return false }
        previous = text
        repeatChange = changed && seconds > 2
        last = now
        return true
    }
}

// Read cumulative counters only when a heartbeat is already due.
final class MacSampler {
    private var ticks: (UInt64, UInt64)?
    private var task: (pid_t, UInt64, TimeInterval)?
    private let host = mach_host_self()
    deinit { mach_port_deallocate(mach_task_self_, host) }

    private func read<T>(_ name: String, _ initial: T) -> T? {
        var value = initial
        var size = MemoryLayout<T>.size
        let result = withUnsafeMutableBytes(of: &value) {
            sysctlbyname(name, $0.baseAddress, &size, nil, 0)
        }
        return result == 0 && size == MemoryLayout<T>.size ? value : nil
    }

    private lazy var model: String? = {
        var bytes = [CChar](repeating: 0, count: 128)
        var size = bytes.count
        guard sysctlbyname("machdep.cpu.brand_string", &bytes, &size, nil, 0) == 0 else { return nil }
        return String(cString: bytes)
    }()

    func sample(pid: pid_t?) -> [String: Any] {
        let system = ProcessInfo.processInfo
        var result: [String: Any] = ["count": system.processorCount, "total": system.physicalMemory]
        result["model"] = model
        var cpu = host_cpu_load_info()
        var n = mach_msg_type_number_t(MemoryLayout.size(ofValue: cpu) / 4)
        let cpuOK = withUnsafeMutablePointer(to: &cpu) { p in
            p.withMemoryRebound(to: integer_t.self, capacity: Int(n)) {
                host_statistics(host, HOST_CPU_LOAD_INFO, $0, &n)
            }
        }
        if cpuOK == KERN_SUCCESS {
            let (user, kernel, idle, nice) = cpu.cpu_ticks
            let busy = UInt64(user) + UInt64(kernel) + UInt64(nice)
            let total = busy + UInt64(idle)
            if let (b, t) = ticks, total > t, busy >= b, total - t >= busy - b {
                result["cpu"] = 100 * Double(busy - b) / Double(total - t)
            }
            ticks = (busy, total)
        }
        var vm = vm_statistics64()
        n = mach_msg_type_number_t(MemoryLayout.size(ofValue: vm) / 4)
        let vmOK = withUnsafeMutablePointer(to: &vm) { p in
            p.withMemoryRebound(to: integer_t.self, capacity: Int(n)) {
                host_statistics64(host, HOST_VM_INFO64, $0, &n)
            }
        }
        if vmOK == KERN_SUCCESS {
            result["available"] = (UInt64(vm.free_count) + UInt64(vm.inactive_count)) * UInt64(vm_page_size)
        }
        if let level = read("kern.memorystatus_vm_pressure_level", Int32(0)) {
            result["pressure"] = [1: 0, 2: 1, 4: 2][Int(level)]
        }
        result["swap"] = read("vm.swapusage", xsw_usage())?.xsu_used
        var info = proc_taskinfo()
        let size = Int32(MemoryLayout.size(ofValue: info))
        if let pid, proc_pidinfo(pid, PROC_PIDTASKINFO, 0, &info, size) == size {
            let now = system.systemUptime
            let runtime = info.pti_total_user + info.pti_total_system
            result["appRam"] = info.pti_resident_size
            if let (oldPID, before, stamp) = task, oldPID == pid, runtime >= before, now > stamp {
                result["appCpu"] = Double(runtime - before) / 1e7 / (now - stamp)
            }
            task = (pid, runtime, now)
        } else {
            task = nil
        }
        return result
    }
}
