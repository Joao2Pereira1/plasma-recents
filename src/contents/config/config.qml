import QtQuick
import org.kde.plasma.configuration

ConfigModel {
    ConfigCategory {
        name: i18n("General")
        icon: "configure"
        source: "configGeneral.qml"
    }
    ConfigCategory {
        name: i18n("Exclusions")
        icon: "edit-delete-remove"
        source: "configExclusions.qml"
    }
    ConfigCategory {
        name: i18n("Shortcuts")
        icon: "configure-shortcuts"
        source: "configShortcuts.qml"
    }
}
