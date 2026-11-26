#pragma once
#include <stdint.h>

/* Same framebuffer as console.h FB_BASE; separate define for the MMU map.
 * Override with -DFB_PHYS=... for non-sweet boards. */
#ifndef FB_PHYS
#define FB_PHYS	0x9c000000UL
#endif

struct mmu_info {
	uint64_t img_lo, img_hi, ttbr;
	uint64_t sctlr_before, sctlr_after;
	int n_l3;
};

int mmu_enable(struct mmu_info *info);
uint64_t mmu_probe(uintptr_t va);
