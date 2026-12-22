# The Databroker does not reuse its port: started again while its old connections are still in
# TIME_WAIT (a minute), it ends with "Address already in use", and its unit starts it again
# only after a crash. Without this, a restart with clients connected leaves the car without VSS.
do_install:append() {
    install -d ${D}${systemd_system_unitdir}/kuksa-databroker.service.d
    printf '[Unit]\nStartLimitIntervalSec=0\n[Service]\nRestart=on-failure\nRestartSec=2\n' \
        > ${D}${systemd_system_unitdir}/kuksa-databroker.service.d/ivx-restart.conf
}
FILES:${PN} += "${systemd_system_unitdir}/kuksa-databroker.service.d"
