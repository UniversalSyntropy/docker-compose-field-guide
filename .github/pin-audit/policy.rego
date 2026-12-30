# Pin audit ignore policy, applied to every image by scripts/pin-audit.sh.
#
# linux-libc-dev holds kernel header files for compiling software. It is
# not a kernel: a container runs the host's kernel. Scanners still attach
# every kernel CVE to the package, so a Debian-based image would fail the
# audit most weeks for a fault it cannot have.
package trivy

import rego.v1

default ignore := false

ignore if input.PkgName == "linux-libc-dev"
