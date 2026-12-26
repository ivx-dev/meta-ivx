# What oFono complains of goes to the journal: its own unit throws it away. And who sits at the car's screen may not call by that alone:
# who may speak to it is named by user (root in its own file, `pipewire` in WirePlumber's, the phone's plugin in its own).
do_install:append() {
    sed -i '/^StandardError=null$/d' ${D}${systemd_system_unitdir}/ofono.service
    ! grep -q '^StandardError' ${D}${systemd_system_unitdir}/ofono.service || bbfatal "ofono.service sends its errors elsewhere"
    policy=${D}${sysconfdir}/dbus-1/system.d/ofono.conf
    sed -i '/<policy at_console="true">/,/<\/policy>/d' $policy
    ! grep -q at_console $policy || bbfatal "oFono's policy is written another way: who may speak to it?"
}
