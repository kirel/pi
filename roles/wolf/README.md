# Wolf runtime ownership

The role owns Wolf's container, GPU restrictions, Steam Fedora image pin and
Steam sandbox policies. Wolf keeps paired clients and app profiles in its live
TOML file. The Steam helper changes only runners named `WolfSteam`, validates
the complete parsed diff and keeps a private configuration backup. It maps the
Fedora home path to the existing installation without moving library data.

Steam uses GOW's Gamescope launcher because Fedora Sway aborts in
`legacy_drm_handle_device` against the pinned Wolf Wayland server. Validate GPU
selection in Gamescope's startup logs; a running container alone is insufficient.

The host's AppArmor user-namespace restriction must stay enabled. Only Steam
selects `wolf-steam`; the base profile retains Docker-style filesystem guards
and denies mounts. `/usr/bin/bwrap` transitions into a confined child that can
create the mount namespace and switch its root. The lowercase `cx` preserves
Steam runtime loader paths; uppercase `Cx` makes `pv-adverb` fail to load
`libdl.so.2`. Neither transition permits unconfined execution.

`steam-seccomp.json` is the [Moby default at a0fa70805f74](https://github.com/moby/profiles/blob/a0fa70805f742f7da15b367770d802ea2a86c68b/seccomp/default.json)
plus conditional `pivot_root` for the Steam runner's already existing
`CAP_SYS_ADMIN`. It does not add container capabilities. Wolf's Docker API
requires the seccomp JSON inline in `SecurityOpt`, so the helper projects the
installed policy file into only the Steam runner's `base_create_json`.

Before deployment, check native sessions and connected lobby participants.
Loading a changed AppArmor profile affects processes already using that profile;
changing the saved app definition requires a Wolf restart. Do not interrupt
active streams. Do not deploy the whole role merely to activate an isolated
runtime change when unrelated drift is present.

Verify `wolf-steam (enforce)` and `wolf-steam//bubblewrap (enforce)`, UID 1000,
Seccomp mode 2, a successful Steam-user UID-map/Bubblewrap probe, Steam webhelper
processes, GPU Vulkan selection, and the original library paths. Keep a
Docker-default negative control confined; it must still reject Bubblewrap's
mount. Check unrelated containers and the global AppArmor restriction unchanged.
Screen, game and controller acceptance still require a user test.

Retain private configuration backups and old data/images. There is no Edge
fallback. If a policy regression occurs, stop only the unused failing Steam
lobby, preserve Fedora and restore the previous policy revision; do not disable
AppArmor or seccomp globally. Remove profiles only when no processes use them.
