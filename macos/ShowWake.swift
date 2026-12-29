import Foundation
import IOKit.pwr_mgt

// Process-owned assertions. Never change persistent energy settings.
final class ShowWake {
    static let modes = ["Automatisch", "Immer wach", "Aus"]
    private var system: IOPMAssertionID = 0
    private var display: IOPMAssertionID = 0
    private var phase: Bool?
    private(set) var status = "unknown"

    private func assertion(_ kind: String, _ id: inout IOPMAssertionID, _ wanted: Bool) {
        if wanted && id == 0 {
            var created: IOPMAssertionID = 0
            if IOPMAssertionCreateWithName(kind as CFString, IOPMAssertionLevel(kIOPMAssertionLevelOn),
                    "StageWatch · Einlass bis einschließlich Showende" as CFString, &created) == kIOReturnSuccess {
                id = created
            }
        } else if !wanted && id != 0 && IOPMAssertionRelease(id) == kIOReturnSuccess {
            id = 0
        }
    }

    func update(mode: String, demand: Bool?) {
        if let demand { phase = demand }
        let wanted = mode == "Immer wach" || (mode == "Automatisch" && phase == true)
        assertion(kIOPMAssertionTypePreventUserIdleSystemSleep, &system, wanted)
        assertion(kIOPMAssertionTypePreventUserIdleDisplaySleep, &display, wanted)
        if (system != 0) != wanted || (display != 0) != wanted {
            status = "error"
        } else if wanted {
            status = "on"
        } else {
            status = mode == "Automatisch" && phase == nil ? "unknown" : "off"
        }
    }

    static func label(_ status: String) -> String {
        switch status {
        case "on": return "Mac und Display wach"
        case "off": return "Wachschutz aus"
        case "error": return "Wachschutz nicht vollständig bestätigt"
        default: return "Wachschutz unbekannt"
        }
    }

    func forgetPhase() { phase = nil }

    func stop() {
        phase = nil
        update(mode: "Aus", demand: nil)
    }

    deinit { stop() }
}
