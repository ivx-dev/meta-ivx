# The car's Bluetooth (IVX-IMP M4, section 5): what phones see of it, and who in the car may speak to it.
FILESEXTRAPATHS:prepend := "${THISDIR}/files:"
SRC_URI += "file://10-ivx-bluetooth.conf file://narrow-policy.sed"

IVX_BLUETOOTH_NAME ?= "IVX"

do_install:append() {
    # 0x200420: hands-free, in the class audio and video, with the service audio. Classic Bluetooth alone: nothing here uses LE.
    for set in "Name = ${IVX_BLUETOOTH_NAME}" "Class = 0x200420" "ControllerMode = bredr"; do
        key=${set%% =*}
        grep -q "^#$key = " ${D}${sysconfdir}/bluetooth/main.conf || bbfatal "BlueZ's main.conf has no $key to set"
        sed -i "s/^#$key = .*/$set/" ${D}${sysconfdir}/bluetooth/main.conf
    done
    install -D -m 0644 ${UNPACKDIR}/10-ivx-bluetooth.conf ${D}${systemd_system_unitdir}/bluetooth.service.d/10-ivx-bluetooth.conf
    for file in bluetooth obex; do
        policy=${D}${datadir}/dbus-1/system.d/$file.conf
        sed -i -f ${UNPACKDIR}/narrow-policy.sed $policy
        [ "$(grep -c '<deny send_destination="org.bluez' $policy)" = 1 ] || bbfatal "BlueZ's $file.conf is written another way: who may speak to it?"
    done
}
