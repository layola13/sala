#!/bin/sh
# Install bjq: a streaming jq-compatible JSON query tool written in safe Blood.
# Usage: curl --proto '=https' --tlsv1.2 -fsSL https://blood-lang.org/install-bjq.sh | sh
#
# Downloads the release for this machine over HTTPS, checks it against SHA256SUMS.txt,
# runs it once, and only then moves it into place. Upgrade later with
# `brew upgrade anomalyco/tap/bjq` or by running this script again.
#
# Environment:
#   BJQ_VERSION      install this X.Y.Z instead of the latest release
#   BJQ_INSTALL_DIR  install directory (default: ~/.local/bin)
#   BJQ_LATEST_URL / BJQ_BASE_URL  HTTPS mirror overrides (staging)
#
# Everything lives in main(), called on the last line, so a truncated download runs nothing.
set -eu

die() {
  echo "bjq: $*" >&2
  exit 1
}

need_https() {
  case "$1" in
    https://*) ;;
    *) die "refusing non-HTTPS URL '$1'" ;;
  esac
}

fetch() {
  need_https "$1"
  if command -v curl >/dev/null 2>&1; then
    curl --proto '=https' --tlsv1.2 -fsSL --retry 3 --connect-timeout 15 --max-time 120 -o "$2" "$1"
  elif command -v wget >/dev/null 2>&1; then
    wget --https-only --secure-protocol=TLSv1_2 -q --tries=3 --timeout=120 -O "$2" "$1"
  else
    die "curl or wget is required to download release archives"
  fi
}

sha256_of() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | awk '{ print $1 }'
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$1" | awk '{ print $1 }'
  elif command -v openssl >/dev/null 2>&1; then
    openssl dgst -sha256 -r "$1" | awk '{ print $1 }'
  else
    die "none of sha256sum, shasum or openssl found; cannot verify the download"
  fi
}

has_x86_64_v3() {
  [ -r /proc/cpuinfo ] || return 1
  awk '
    /^flags[ \t]*:/ {
      s = " " $0 " "
      found = 1
      if (s ~ / avx2 / && s ~ / bmi1 / && s ~ / bmi2 / && s ~ / fma / &&
          s ~ / movbe / && s ~ / popcnt / && s ~ / sse4_2 / &&
          (s ~ / abm / || s ~ / lzcnt /)) {
        exit 0
      }
      exit 1
    }
    END { if (!found) exit 1 }
  ' /proc/cpuinfo
}

is_musl() {
  if ls /lib/ld-musl-*.so.1 >/dev/null 2>&1 || ls /usr/lib/ld-musl-*.so.1 >/dev/null 2>&1; then
    if ! ls /lib/*/ld-linux-*.so.* /lib64/ld-linux-*.so.* >/dev/null 2>&1; then
      return 0
    fi
  fi
  return 1
}

detect_target() {
  os="$(uname -s)"
  arch="$(uname -m)"
  case "${os}/${arch}" in
    Darwin/arm64|Darwin/aarch64)
      echo "macos-arm64"
      ;;
    Darwin/x86_64)
      if [ "$(sysctl -n sysctl.proc_translated 2>/dev/null || echo 0)" = "1" ]; then
        echo "macos-arm64"
      else
        die "Intel macOS is not supported yet (Apple Silicon arm64 only)"
      fi
      ;;
    Linux/x86_64|Linux/amd64)
      is_musl && die "musl Linux (e.g. Alpine) is not supported yet (glibc 2.34+ required)"
      if has_x86_64_v3; then echo "linux-x86_64"; else echo "linux-x86_64-baseline"; fi
      ;;
    Linux/aarch64|Linux/arm64)
      is_musl && die "musl Linux (e.g. Alpine) is not supported yet (glibc 2.34+ required)"
      echo "linux-arm64"
      ;;
    *)
      echo "bjq: unsupported platform ${os}/${arch}" >&2
      echo "       supported: macOS arm64, Linux x86_64 (v3 + baseline), Linux arm64" >&2
      echo "       on Windows: irm https://blood-lang.org/install-bjq.ps1 | iex" >&2
      exit 1
      ;;
  esac
}

WORK_DIR=""
STAGED=""
cleanup() {
  if [ -n "${STAGED}" ]; then rm -f "${STAGED}"; fi
  if [ -n "${WORK_DIR}" ]; then rm -rf "${WORK_DIR}"; fi
}

main() {
  install_dir="${BJQ_INSTALL_DIR:-${HOME}/.local/bin}"
  case "${install_dir}" in
    /*) ;;
    *) die "BJQ_INSTALL_DIR must be an absolute path (got '${install_dir}')" ;;
  esac

  # The target is known before any download, so an unsupported machine stops here.
  target="$(detect_target)"

  WORK_DIR="$(mktemp -d 2>/dev/null || mktemp -d -t bjq-install)"
  [ -d "${WORK_DIR}" ] || die "could not create a temporary directory"
  trap cleanup EXIT
  trap 'cleanup; exit 130' INT
  trap 'cleanup; exit 143' TERM

  latest_url="${BJQ_LATEST_URL:-https://blood-lang.org/releases/bjq/latest}"
  if [ -n "${BJQ_VERSION:-}" ]; then
    version="${BJQ_VERSION}"
  else
    fetch "${latest_url}" "${WORK_DIR}/latest" || die "could not read the latest version from ${latest_url}"
    version="$(tr -d '[:space:]' < "${WORK_DIR}/latest")"
  fi
  if ! printf '%s\n' "${version}" | awk '/^[0-9]+\.[0-9]+\.[0-9]+$/ { ok = 1 } END { exit ok ? 0 : 1 }'; then
    die "invalid version '${version}' (expected X.Y.Z)"
  fi

  base_url="${BJQ_BASE_URL:-https://blood-lang.org/releases/bjq/v${version}}"
  need_https "${base_url}"
  archive="bjq-${version}-${target}.tar.gz"

  echo "Installing bjq ${version} (${target}) from ${base_url}..."
  fetch "${base_url}/${archive}" "${WORK_DIR}/${archive}"
  fetch "${base_url}/SHA256SUMS.txt" "${WORK_DIR}/SHA256SUMS.txt"

  # Verify before anything is extracted or installed.
  expected="$(awk -v f="${archive}" '{ n = $2; sub(/^\*/, "", n) } n == f { print tolower($1); exit }' "${WORK_DIR}/SHA256SUMS.txt")"
  case "${expected}" in
    "") die "checksum entry for ${archive} not found in SHA256SUMS.txt" ;;
    *[!0-9a-f]*) die "malformed checksum entry for ${archive} in SHA256SUMS.txt" ;;
  esac
  [ "${#expected}" -eq 64 ] || die "malformed checksum entry for ${archive} in SHA256SUMS.txt"
  actual="$(sha256_of "${WORK_DIR}/${archive}" | tr 'A-F' 'a-f')"
  if [ "${actual}" != "${expected}" ]; then
    echo "bjq: SHA-256 mismatch for ${archive}; nothing was installed" >&2
    echo "  expected: ${expected}" >&2
    echo "  actual:   ${actual}" >&2
    exit 1
  fi

  mkdir -p "${WORK_DIR}/out"
  tar -xzf "${WORK_DIR}/${archive}" -C "${WORK_DIR}/out"
  bin_path="$(find "${WORK_DIR}/out" -type f -name bjq | head -n 1)"
  [ -n "${bin_path}" ] || die "binary not found inside ${archive}"

  # Stage next to the destination so the final mv is an atomic rename, and run the staged
  # copy once: a binary that can't start on this machine never replaces a working one.
  mkdir -p "${install_dir}"
  STAGED="${install_dir}/.bjq.tmp.$$"
  cp "${bin_path}" "${STAGED}"
  chmod 755 "${STAGED}"
  if ! smoke_out="$("${STAGED}" --version 2>&1)"; then
    echo "bjq: the downloaded binary failed to run on this machine; nothing was installed." >&2
    [ -z "${smoke_out}" ] || echo "  ${smoke_out}" >&2
    if [ "$(uname -s)" = "Linux" ]; then
      echo "bjq: prebuilt Linux binaries need glibc 2.34+ (e.g. Ubuntu 22.04+, Debian 12+, Fedora 35+, RHEL 9+)." >&2
    fi
    exit 1
  fi
  mv -f "${STAGED}" "${install_dir}/bjq"
  STAGED=""

  echo "Installed bjq ${version} to ${install_dir}/bjq"
  case ":${PATH}:" in
    *":${install_dir}:"*) ;;
    *)
      echo "Note: add ${install_dir} to your PATH:"
      echo "  export PATH=\"${install_dir}:\$PATH\""
      ;;
  esac
  printf '%s\n' "${smoke_out}"
  echo "Upgrade later with: brew upgrade anomalyco/tap/bjq, or run this installer again."
}

main "$@"
