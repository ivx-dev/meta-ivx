What IVX's targets set over Theia's own defaults, by machine: `theia manifest services --overrides theia/config --out DIR` merges
`<machine>/*.json` after Theia's deploy/config, by the children's names.

`master/executor.json`: rds starts. Theia leaves it off for any rig, as it needs the shared memory of RouDi; our images have it.
