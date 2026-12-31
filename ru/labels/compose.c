/* Host-only label compositor for the asset compiler's uncompressed XBM rows. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "u8g2.h"

typedef struct {
    unsigned x, y, right, bottom, baseline;
    const char* flags;
    const char* text;
} Label;

typedef struct {
    unsigned width, height, count;
    const Label* lines;
} Layout;

#include "layouts.h"

static uint8_t surface[128 * 64 / 8];
static unsigned stride;
static const Label* current;
static int inverse;

static void pixel(unsigned x, unsigned y, int black) {
    assert(x >= current->x && x <= current->right);
    assert(y >= current->y && y <= current->bottom);
    uint8_t* octet = surface + y * stride + x / 8;
    unsigned mask = 1u << (x % 8);
    if(black) *octet |= mask;
    else *octet &= ~mask;
}

uint8_t u8g2_IsIntersection(
    u8g2_t* fb,
    u8g2_uint_t x0,
    u8g2_uint_t y0,
    u8g2_uint_t x1,
    u8g2_uint_t y1) {
    return 1;
}

void u8g2_DrawHVLine(
    u8g2_t* fb,
    u8g2_uint_t x,
    u8g2_uint_t y,
    u8g2_uint_t len,
    uint8_t dir) {
    assert(dir == 0);
    for(unsigned i = 0; i < len; i++) pixel(x + i, y, !inverse);
}

static void compose(const Layout* layout) {
    u8g2_t fb = {0};
    u8g2_SetFontMode(&fb, 1);
    u8g2_SetFontPosBaseline(&fb);
    assert(layout->width <= 128 && layout->height <= 64);
    stride = (layout->width + 7) / 8;
    for(unsigned i = 0; i < layout->count; i++) {
        current = &layout->lines[i];
        const char* flags = current->flags;
        inverse = strchr(flags, 'I') != NULL;
        assert(current->right < layout->width && current->bottom < layout->height);
        for(unsigned y = current->y; y <= current->bottom; y++) {
            for(unsigned x = current->x; x <= current->right; x++) pixel(x, y, inverse);
        }
        const uint8_t* font = u8g2_font_haxrcorp4089_tr;
        if(strchr(flags, 'B')) font = u8g2_font_helvB08_tr;
        if(strchr(flags, 'T')) font = small_font;
        u8g2_SetFont(&fb, font);
        assert(u8g2_IsAllValidUTF8(&fb, current->text));
        unsigned width = u8g2_GetUTF8Width(&fb, current->text);
        unsigned room = current->right + 1 - current->x;
        if(width > room) {
            fprintf(stderr, "Too wide: %s (%u > %u)\n", current->text, width, room);
            exit(1);
        }
        unsigned left = current->x;
        if(strchr(flags, 'C')) left += (room - width) / 2;
        if(strchr(flags, 'R')) left += room - width;
        u8g2_DrawUTF8(&fb, left, current->baseline, current->text);
    }
}

int main(int argc, char** argv) {
    size_t count = sizeof(layouts) / sizeof(*layouts);
    if(argc == 1) {
        for(size_t i = 0; i < count; i++) compose(&layouts[i]);
        return 0;
    }
    if(argc != 4) return 1;
    size_t index = strtoul(argv[1], NULL, 10);
    if(index >= count) return 1;
    const Layout* layout = &layouts[index];
    if(layout->width != strtoul(argv[2], NULL, 10) ||
       layout->height != strtoul(argv[3], NULL, 10)) return 1;
    size_t size = ((layout->width + 7) / 8) * layout->height;
    if(fread(surface, 1, size, stdin) != size || getchar() != EOF) return 1;
    compose(layout);
    return fwrite(surface, 1, size, stdout) == size ? 0 : 1;
}
