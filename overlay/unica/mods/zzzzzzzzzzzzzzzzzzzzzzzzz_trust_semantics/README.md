# Trust semantics compatibility

This module applies after `phonefarm_consistency` for `star2lte` trust-profile builds.

- Package Manager, Overlay Manager, runtime-permission, and role metadata enable optional fs-verity hardening only when the framework reports real kernel support. Low-level verity operations, signed font handling, and mandatory package-install failure behavior remain unchanged.
- The storage monitor calls Samsung's F2FS node ioctl only when `/data` is actually mounted as F2FS. On ext4 it uses the filesystem's real free-inode count.
- A dedicated `sf` cpuset is created before SurfaceFlinger starts. Existing donor task profiles then join SurfaceFlinger to that child and GPIS changes the child mask instead of attempting to write the kernel's read-only root cpuset mask.

The module is hash-guarded against the validated `phonefarm_consistency` services.jar and is idempotent.

The two optional permission/role injector adapters precede the permission
module in system-server classpath. Its original main persistence classes,
state classes, backup/write logic and signed APEX remain intact. Both adapters
are identical in the original S25 FE and active updated permission module.
Their ABI and original callback targets must be checked for future APEX
revisions. The build fails closed for an unreviewed preinstalled permission
CAPEX. This does not add fs-verity protection to the old kernel.
