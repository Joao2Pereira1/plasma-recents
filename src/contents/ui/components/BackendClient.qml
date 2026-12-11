import QtQuick
import org.kde.plasma.plasma5support as Plasma5Support

// Shared JSON-over-CLI bridge to src/contents/scripts/main.py.
Item {
    id: client

    visible: false
    width: 0
    height: 0

    readonly property string helperPath: decodeURIComponent(
        Qt.resolvedUrl("../../scripts/main.py").toString().replace(/^file:\/\//, "")
    )

    function shQuote(value) {
        return "'" + String(value).replace(/'/g, "'\\''") + "'"
    }

    function localPathFromUrl(url) {
        var value = String(url || "")
        if (value.startsWith("file://")) {
            value = value.replace("file://", "")
        }
        return decodeURIComponent(value)
    }

    function parseJsonResponse(stdout) {
        const clean = String(stdout || "").trim()
        if (!clean) return null
        return JSON.parse(clean)
    }

    function runRaw(args, callback) {
        const command = "python3 " + shQuote(helperPath) + (args ? " " + args : "")
        executable.exec(command, callback)
    }

    function callJson(args, onSuccess, onError, defaultErrorMessage) {
        runRaw(args, function(cmd, exitCode, exitStatus, stdout, stderr) {
            let payload = null
            try {
                payload = parseJsonResponse(stdout)
            } catch (err) {
                console.log("BackendClient JSON parse error:", err.message, stdout)
                if (onError) {
                    onError("Invalid data received from backend.", null, exitCode, stderr)
                }
                return
            }

            if (exitCode !== 0 || !payload || payload.ok === false) {
                const msg = (payload && payload.error)
                    ? String(payload.error)
                    : (defaultErrorMessage || "Backend command failed.")
                if (onError) {
                    onError(msg, payload, exitCode, stderr)
                }
                return
            }

            if (onSuccess) {
                onSuccess(payload)
            }
        })
    }

    Plasma5Support.DataSource {
        id: executable
        engine: "executable"
        connectedSources: []

        property var callbacks: ({})

        function uniqueCommand(cmd) {
            let candidate = cmd
            while (connectedSources.indexOf(candidate) !== -1 || callbacks[candidate]) {
                candidate += " "
            }
            return candidate
        }

        function exec(cmd, callback) {
            const commandId = uniqueCommand(cmd)
            if (callback) {
                callbacks[commandId] = callback
            }
            connectSource(commandId)
        }

        onNewData: function(sourceName, data) {
            const callback = callbacks[sourceName]
            if (callback) {
                callback(
                    sourceName,
                    data["exit code"],
                    data["exit status"],
                    data["stdout"] || "",
                    data["stderr"] || ""
                )
                delete callbacks[sourceName]
            }
            disconnectSource(sourceName)
        }
    }
}
