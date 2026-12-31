/* Host-side test of the actual u8g2 decoder. Replace the LCD with a scanline buffer. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "u8g2.h"

static char screen[11][128];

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
    if(len && y < 11 && x < 128) {
        assert(x + len <= 128);
        memset(&screen[y][x], '#', len);
    }
}

int main(void) {
    const uint8_t* fonts[] = {
        u8g2_font_helvB08_tr, u8g2_font_haxrcorp4089_tr, u8g2_font_profont11_mr};
    u8g2_t fb = {0};
    u8g2_SetFontMode(&fb, 1);
    u8g2_SetFontPosBaseline(&fb);
    char line[256];
    while(fgets(line, sizeof(line), stdin)) {
        const char* text = line + 1;
        line[strcspn(line, "\n")] = '\0';
        int index = line[0] - '0';
        assert(index >= 0 && index < 3);
        u8g2_SetFont(&fb, fonts[index]);
        assert(u8g2_IsAllValidUTF8(&fb, text));
        unsigned width = u8g2_GetUTF8Width(&fb, text);
        assert(width <= 128);
        memset(screen, '.', sizeof(screen));
        u8g2_DrawUTF8(&fb, 0, 9, text);
        printf("%u\n", width);
        for(unsigned row = 0; row < 11; row++) printf("%.*s\n", 128, screen[row]);
    }
    return 0;
}
