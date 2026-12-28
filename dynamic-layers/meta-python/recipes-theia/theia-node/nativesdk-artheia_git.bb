require artheia.inc
inherit nativesdk

# Not python3-modules: that has Tk, and with it a desktop's libraries.
RDEPENDS:${PN} += "nativesdk-python3-textx nativesdk-python3-jinja2 nativesdk-python3-click nativesdk-python3-pyyaml \
    nativesdk-python3-misc nativesdk-python3-json nativesdk-python3-logging nativesdk-python3-compression nativesdk-python3-email \
    nativesdk-python3-unixadmin nativesdk-python3-pprint nativesdk-python3-difflib \
    nativesdk-python3-threading nativesdk-python3-io nativesdk-python3-crypt nativesdk-python3-xml"
