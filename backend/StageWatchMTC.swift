// StageWatch input only. Output is [hh, mm, ss, ff, rate code, reconstruction offset].
import CoreMIDI
import Foundation

struct Decoder {
    private var quarter = [Int](repeating: 0, count: 8)
    private var direction = 0
    private var expected = -1
    private var sysex: [Int] = []

    mutating func receive(_ value: Int) -> [Int]? {
        let index = value >> 4
        if index != expected {
            guard index == 0 || index == 7 else { expected = -1; return nil }
            direction = index == 0 ? 1 : -1
        }
        quarter[index] = value & 15
        expected = index + direction
        guard !(0...7).contains(expected) else { return nil }
        expected = -1
        guard quarter[7] < 8 else { return nil }
        return [quarter[6] + 16 * (quarter[7] & 1), quarter[4] + 16 * quarter[5],
                quarter[2] + 16 * quarter[3], quarter[0] + 16 * quarter[1],
                quarter[7] >> 1, 2 * direction]
    }

    mutating func part(_ status: Int, _ data: [Int]) -> [Int]? {
        if status == 1 { sysex = data; return nil }
        guard !sysex.isEmpty, (status == 2 || status == 3), sysex.count + data.count <= 8
        else { sysex = []; return nil }
        sysex += data
        guard status == 3 else { return nil }
        defer { sysex = [] }
        guard sysex.count == 8, sysex[0] == 127, sysex[2] == 1, sysex[3] == 1 else { return nil }
        expected = -1
        return [sysex[4] & 31, sysex[5], sysex[6], sysex[7], sysex[4] >> 5, 0]
    }

    mutating func packet(_ word: UInt32, _ second: UInt32) -> [Int]? {
        // Only group zero. MIDI 1.0 System and two-word SysEx7 UMPs.
        if word >> 16 == 0x10f1 { return receive(Int((word >> 8) & 127)) }
        guard word >> 24 == 0x30 else { return nil }
        let count = Int(word >> 16 & 15)
        guard count <= 6 else { return nil }
        let pair = UInt64(word) << 32 | UInt64(second)
        let bytes = (0..<count).map { Int((pair >> (40 - $0 * 8)) & 127) }
        return part(Int(word >> 20 & 15), bytes)
    }
}

func selfTest() {
    var decoder = Decoder()
    let parts: [UInt32] = [3,16,34,48,65,80,107,114]
    let words = parts.map { 0x10f10000 | ($0 << 8) }
    precondition(words.compactMap { decoder.packet($0, 0) } == [[11,1,2,3,1,2]])
    precondition(words.reversed().compactMap { decoder.packet($0, 0) } == [[11,1,2,3,1,-2]])
    precondition(words.dropFirst().compactMap { decoder.packet($0, 0) }.isEmpty)
    precondition(decoder.packet(0x30167f00, 0x01012a10) == nil)
    precondition(decoder.packet(0x30321609, 0) == [10,16,22,9,1,0])
    precondition(decoder.packet(0x20903c70, 0) == nil)
}

func listen(client: MIDIClientRef, endpoint: MIDIEndpointRef) {
    var port: MIDIPortRef = 0
    let offsets = [MemoryLayout<MIDIEventList>.offset(of: \.packet)!,
                   MemoryLayout<MIDIEventPacket>.offset(of: \.words)!]
    let sizes = [1,1,1,2,2,4,1,1,2,2,2,3,3,4,4,4]
    let queue = DispatchQueue(label: "StageWatch.MTC")
    let capacity = DispatchSemaphore(value: 128)
    var decoder = Decoder()
    let status = MIDIInputPortCreateWithProtocol(client, "StageWatch MTC" as CFString, ._1_0, &port) { list, _ in
        // EventList packets have variable size. Advance with the CoreMIDI helper.
        var packet = UnsafeRawPointer(list).advanced(by: offsets[0]).assumingMemoryBound(to: MIDIEventPacket.self)
        for _ in 0..<list.pointee.numPackets {
            let count = Int(packet.pointee.wordCount)
            let words = UnsafeRawPointer(packet).advanced(by: offsets[1]).assumingMemoryBound(to: UInt32.self)
            var index = 0
            while index < count {
                let first = words[index]
                let size = sizes[Int(first >> 28)]
                guard index + size <= count else { break }
                if first >> 16 == 0x10f1 || first >> 24 == 0x30 {
                    let second = size == 2 ? words[index + 1] : 0
                    guard capacity.wait(timeout: .now()) == .success else { break }
                    queue.async {
                        defer { capacity.signal() }
                        if let value = decoder.packet(first, second) {
                            FileHandle.standardOutput.write(Data("\(value)\n".utf8))
                        }
                    }
                }
                index += size
            }
            packet = UnsafePointer(MIDIEventPacketNext(packet))
        }
    }
    guard status == noErr, MIDIPortConnectSource(port, endpoint, nil) == noErr else { exit(3) }
    let parent = getppid()
    while parent != 1 && getppid() == parent {
        RunLoop.current.run(until: Date(timeIntervalSinceNow: 1))
        guard (0..<MIDIGetNumberOfSources()).contains(where: { MIDIGetSource($0) == endpoint }) else { break }
    }
    MIDIPortDisconnectSource(port, endpoint)
    MIDIPortDispose(port)
}

guard CommandLine.arguments.count == 2 else { exit(2) }
let arg = CommandLine.arguments[1]
if arg == "--selftest" { selfTest(); exit(0) }
var client: MIDIClientRef = 0
guard MIDIClientCreateWithBlock("StageWatch" as CFString, &client, nil) == noErr else { exit(1) }
var names: [[String:String]] = []
for i in 0..<MIDIGetNumberOfSources() {
    let source = MIDIGetSource(i)
    var uid: Int32 = 0
    guard MIDIObjectGetIntegerProperty(source, kMIDIPropertyUniqueID, &uid) == noErr else { continue }
    if "\(uid)" == arg {
        listen(client: client, endpoint: source)
        MIDIClientDispose(client)
        exit(0)
    }
    var name: Unmanaged<CFString>?
    MIDIObjectGetStringProperty(source, kMIDIPropertyDisplayName, &name)
    let display = (name?.takeRetainedValue() as String?) ?? "\(uid)"
    if names.count < 64 { names.append(["uid":"\(uid)", "name": String(display.prefix(64))]) }
}
MIDIClientDispose(client)
guard arg == "list" else { exit(4) }
FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject: names))
print("")
