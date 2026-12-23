SUMMARY = "Nina's rules for the car: the built image of her personality"
DESCRIPTION = "What nina-car's README ('Her rules in the car') lists, and nothing else of domains/."
HOMEPAGE = "https://github.com/nina-ai-dev/nina-car-personality-plugin"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://LICENSE;md5=175792518e4ac015ab6696d16c4f607e"

# The two belong together: her.rows is of the nina-narratives that the image was built from
# (nina-car's PIN_CAR_PERSONALITY and PIN_NARRATIVES).
SRC_URI = "git://github.com/nina-ai-dev/nina-car-personality-plugin.git;protocol=https;branch=main;name=personality \
           git://github.com/nina-ai-dev/nina-narratives.git;protocol=https;branch=main;name=narratives;destsuffix=narratives"
SRCREV_personality = "da9729774d666d413f97e843667d4dc699bbc449"
SRCREV_narratives = "84b6352aa8c4f5814687e8454fe8908417b136d3"
SRCREV_FORMAT = "personality_narratives"
PV = "0.1+git"

inherit allarch
do_configure[noexec] = "1"
do_compile[noexec] = "1"

do_install() {
    to=${D}${datadir}/nina/rules/personality
    install -d $to/domains/ontology/port
    install -m 0644 ${S}/plugin.yaml $to/
    install -m 0644 ${S}/domains/composition.yaml ${S}/domains/image.golden $to/domains/
    cp -r --no-preserve=ownership,mode ${S}/domains/build $to/domains/
    install -m 0644 ${UNPACKDIR}/narratives/ontology/port/her.rows $to/domains/ontology/port/
}
FILES:${PN} = "${datadir}/nina"
