// macOS monotonic timestamps after each completed player view.
#include <time.h>
#include <stdio.h>
static unsigned long long view_start_ns, view_end_ns;
static void count_view(void) {
    view_end_ns = clock_gettime_nsec_np(CLOCK_MONOTONIC);
    if (!view_start_ns) view_start_ns = view_end_ns;
}
void boom_report_window(unsigned n) {
    fprintf(stderr, "\nFRAME_WINDOW %u %u %llu\n", n, n ? n - 1 : 0, view_end_ns - view_start_ns);
}
