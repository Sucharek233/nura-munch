# Building and flashing

## CI (GitHub Actions)

Every push to `main` that touches `device/`, `config/` or `scripts/`, and a
weekly schedule, runs [.github/workflows/build.yml](../.github/workflows/build.yml).
The run's artifact contains:

- `boot-xiaomi-munch.img`: kernel + initramfs (Android boot image)
- `rootfs-xiaomi-munch.img.xz`: the rootfs image

It can also be started by hand from the Actions tab (*Run workflow*).

## Local build (Linux or WSL)

Everything lives in `~/nura-munch-dev` (pmbootstrap checkout, work folder,
config), separate from any other pmbootstrap setup on the machine.

```sh
scripts/pmb-setup.sh          # once: pmbootstrap + pmaports, links device/* in
scripts/build.sh kernel       # build only the kernel package
scripts/build.sh image        # build everything, export images to out/
```

pmbootstrap needs `sudo` (chroots, loop devices). It asks for the password
when it needs it, so run it in a terminal, not from an unattended script.

### Checksums

After changing any file listed in an APKBUILD's `source=`, refresh the
`sha512sums=` block. This needs no sudo or pmbootstrap:

```sh
scripts/update-checksums.sh                         # all packages
scripts/update-checksums.sh device-xiaomi-munch     # one package
```

## Flashing (keeps Android intact)

**Never flash or erase `userdata` on a phone you use.** The commands below
only write the `pmOS_root` partition, and boot the kernel from RAM.

```sh
xz -d rootfs-xiaomi-munch.img.xz
fastboot flash pmOS_root rootfs-xiaomi-munch.img
fastboot boot boot-xiaomi-munch.img
```

`fastboot boot` doesn't write the boot partition: a normal reboot goes back
to Android.

The pmOS initramfs finds the root filesystem inside the image written to
`pmOS_root`. The boot image carries the image's partition UUIDs, so use a
boot.img and rootfs from the **same build**.
