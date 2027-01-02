SUMMARY = "Nina's rules for the car: the built image of her personality"
DESCRIPTION = "Her image, and beside it every member's manifest and interfaces, which her core reads to open the \
composition (timers, situations and the rest). Of her ontology her port's rows and what she reads of the car alone."
HOMEPAGE = "https://github.com/ivx-dev/nina-car-personality-plugin"
PR = "r1"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://LICENSE;md5=175792518e4ac015ab6696d16c4f607e"

# The two belong together: her.rows and car-readings.yaml are of the nina-narratives that the image was built from.
require nina-car-rules-pins.inc
SRC_URI = "git://github.com/ivx-dev/nina-car-personality-plugin.git;protocol=https;branch=main;name=personality \
           git://github.com/nina-ai-dev/nina-narratives.git;protocol=https;branch=main;name=narratives;destsuffix=narratives"
SRCREV_personality = "${NINA_CAR_PERSONALITY}"
SRCREV_narratives = "${NINA_NARRATIVES}"
SRCREV_FORMAT = "personality_narratives"
PV = "0.1+git"

inherit allarch ivx-rising ivx-notices
do_configure[noexec] = "1"
do_compile[noexec] = "1"

do_install() {
    to=${D}${datadir}/nina/rules/personality
    install -d $to/domains/ontology/port $to/domains/ontology/fields
    install -m 0644 ${S}/plugin.yaml $to/
    # domains/ontology is a link into a checkout of nina-narratives: a car has the two files below, and never
    # the rest of fields/: provides.yaml holds a home's rows, which must not be found in a car.
    tar -C ${S}/domains --exclude=./ontology -cf - . | tar -C $to/domains --no-same-owner --no-same-permissions -xf -
    install -m 0644 ${UNPACKDIR}/narratives/ontology/port/her.rows $to/domains/ontology/port/
    install -m 0644 ${UNPACKDIR}/narratives/ontology/fields/car-readings.yaml $to/domains/ontology/fields/
    # The car's contracts come with her rules: what her core may tell them (nina-car core/carcore/faults). Without this one no fault is told.
    [ -f $to/domains/contracts/car_faults.yaml ] || bbfatal "her rules have no contract of the car's faults"
}
FILES:${PN} = "${datadir}/nina"
