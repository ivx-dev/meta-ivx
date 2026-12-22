# AGL's climate service is a second provider of the cabin's values: see
# packagegroup-agl-kuksa-val-databroker.bbappend.
RDEPENDS:${PN}-platform:remove = "agl-service-hvac"
