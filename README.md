# meta-ivx
AGL downstream Yocto distribution and integration recipes

## M0 downstream layer

The candidate base is AGL UCB Vimba 22.0.1 on Wrynose. This metadata-only
layer reserves the product collection. Recipes and activation policy await
an approved provider inventory. Keep machine selection in meta-ivx-bsp.

[Reference projects](release/vimba-22.0.1.json) records the path, resolved
remote and immutable Git revision for all 34 projects in the published
[Pi 4 build manifest](https://download.automotivelinux.org/AGL/release/vimba/22.0.1/raspberrypi4/raspberrypi4_repo_default.xml).
The observed XML SHA-256 was
`959de1c36faa3188776e50918d9fdf4d5bbf3134712aca7f536e886fac915d13`.
The release manifest repository commit is `afc93a6e9b028d3f59f48f1601c8e153f926517d`.
Run `scripts/ci host` for static lock checks. The integration workspace pins
this layer and compares prepared trees before handing off to BitBake.

The Pi inventory is a starting point for qualification. Recipe downloads,
firmware rights, compiler provenance, private keys, boot and physical behavior
need independent evidence. Keep the upstream demo isolated from vehicle networks.
