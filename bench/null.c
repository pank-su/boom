// Standalone harness for benchmarking the unmodified C reference only.
#include <stdint.h>
#include <time.h>
#include <unistd.h>
#include "doomgeneric.h"
void DG_Init(void) {}
void DG_DrawFrame(void) {}
void DG_SleepMs(uint32_t ms) { usleep(1000*ms); }
uint32_t DG_GetTicksMs(void) {return (uint32_t)(clock_gettime_nsec_np(CLOCK_MONOTONIC)/1000000);}
int DG_GetKey(int *down,unsigned char *key) {return 0;}
void DG_SetWindowTitle(const char *s) {}
int main(int argc, char **argv){doomgeneric_Create(argc,argv); for(;;)doomgeneric_Tick();}
