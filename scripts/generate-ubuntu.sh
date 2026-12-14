#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob
for suite in noble resolute; do
    for channel in stable testing; do
        pool="public/pool/ubuntu/$suite/$channel"
        mkdir -p "$pool"
        for arch in all arm64; do
            for deb in "ubuntu/$suite/$channel/$arch"/*.deb; do
                actual="$(dpkg-deb -f "$deb" Architecture)"
                [[ "$actual" == "$arch" ]] || { echo "::error::$deb has architecture $actual"; exit 1; }
                dpkg --validate-pkgname "$(dpkg-deb -f "$deb" Package)"
                dpkg --validate-version "$(dpkg-deb -f "$deb" Version)"
                test ! -e "$pool/${deb##*/}"
                cp -- "$deb" "$pool/"
            done
        done
        (
            cd public
            dir="dists/$suite/$channel/binary-arm64"
            mkdir -p "$dir"
            apt-ftparchive packages "pool/ubuntu/$suite/$channel" > "$dir/Packages"
            gzip -n -c "$dir/Packages" > "$dir/Packages.gz"
        )
    done
done
