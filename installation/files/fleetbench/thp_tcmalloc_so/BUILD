# Shared Google TCMalloc for LD_PRELOAD (THP study, allocator comparison E10). Not part of fleetbench.
cc_binary(
    name = "libtcmalloc.so",
    linkshared = True,
    deps = ["@com_google_tcmalloc//tcmalloc"],
)
