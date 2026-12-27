/* SPDX-License-Identifier: MIT
 * What the stopwatch shows, on the disk: the unit may end an app at any moment and without a word.
 *
 * main.qml tells every start, stop, lap and reset, and it is written at once, with the unit's clock at that moment. So a watch that runs goes on
 * where it would be, however the app ended, as long as the unit itself was not restarted. That starts the unit's clock again, and the time of day
 * may have been corrected meanwhile: then the watch comes back stopped, at the time that was written last. For that, a running one is also
 * written every half minute, when the app leaves the screen, and when the unit closes it.
 *
 * Two files, written in turn, each with a number that goes up and a checksum: one cut off by a loss of power leaves the other. Their size never
 * changes, so after the first two a full disk does not matter. The kit's tile.cpp calls this at the moments that host/tile.h names. */
#include "tile.h"
#include "log.h"
enum { KEEP_LAPS = 99, KEEP_EVERY = 30000, KEEP_SAME = 30 /* seconds */, KEEP_MOST = 0x7fffffff };
struct KeepLap { int number, lap, total; };
struct Keep {
  char mark[4];
  DWORD turn;
  int running, elapsed;                                  /* milliseconds, at the moment `at` of the unit's clock */
  DWORD at;
  int began;                                             /* when that clock began, in seconds since 2000; 0: not known */
  int count;
  KeepLap laps[KEEP_LAPS];                               /* the oldest first */
  DWORD sum;
};
static Keep keep;
static DWORD keep_wrote;

static DWORD keep_sum(const Keep &k)                     /* FNV-1a */
{
  DWORD h = 2166136261u;
  const BYTE *b = (const BYTE *)&k;
  for (unsigned i = 0; i < sizeof k - sizeof k.sum; i++) h = (h ^ b[i]) * 16777619u;
  return h;
}

static int keep_began()
{
  unsigned short t[8] = {};                              /* SYSTEMTIME: year, month, day of the week, day, hour, minute, second */
  HANDLE core = LoadLibraryW(L"coredll.dll");
  void (*get)(void *) = core ? (void (*)(void *))GetProcAddressW(core, L"GetSystemTime") : 0;
  if (!get) return 0;
  get(t);
  if (t[0] < 2025 || t[0] > 2060 || t[1] < 1 || t[1] > 12) return 0;
  static const unsigned short before[12] = { 0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334 };
  int y = t[0] - 2000, days = y * 365 + (y + 3) / 4 + before[t[1] - 1] + (t[1] > 2 && y % 4 == 0) + t[3] - 1;
  return days * 86400 + t[4] * 3600 + t[5] * 60 + t[6] - (int)GetTickCount() / 1000;
}

static bool keep_read(int which, Keep &k)
{
  wchar_t path[320];
  DWORD n = 0;
  wsprintfW(path, L"%sdata\\watch.%c", tile_base(), 'a' + which);
  HANDLE f = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, 0, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, 0);
  if (f == INVALID_HANDLE_VALUE) return false;
  bool ok = ReadFile(f, &k, sizeof k, &n, 0) && n == sizeof k;
  CloseHandle(f);
  if (!ok || memcmp(k.mark, "SW01", 4) || k.sum != keep_sum(k) || k.elapsed < 0 || k.count < 0 || k.count > KEEP_LAPS) return false;
  for (int i = 0; i < k.count; i++) if (k.laps[i].number <= (i ? k.laps[i - 1].number : 0)) return false;
  return true;
}

static void keep_write()
{
  static bool failed;
  wchar_t path[320];
  DWORD n = 0;
  memcpy(keep.mark, "SW01", 4);
  keep.turn++;
  keep.began = keep_began();
  keep.sum = keep_sum(keep);
  keep_wrote = GetTickCount();
  wsprintfW(path, L"%sdata\\watch.%c", tile_base(), 'a' + (int)(keep.turn & 1));
  HANDLE f = CreateFileW(path, GENERIC_WRITE, 0, 0, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0);     /* in place: needs no room on a full disk */
  bool ok = f != INVALID_HANDLE_VALUE;
  if (ok) {
    ok = WriteFile(f, &keep, sizeof keep, &n, 0) && n == sizeof keep && FlushFileBuffers(f);
    CloseHandle(f);
  }
  if (!ok && !failed) ihu_log(L"[keep] the time cannot be saved: error %u", GetLastError());
  failed = !ok;
}

/* The time of a running watch, moved on to now */
static void keep_count()
{
  if (!keep.running) return;
  DWORD now = GetTickCount(), sum = (DWORD)keep.elapsed + (now - keep.at);
  keep.elapsed = sum > KEEP_MOST ? (int)KEEP_MOST : (int)sum;
  keep.at = now;
}
static void keep_now() { if (keep.running) { keep_count(); keep_write(); } }
static void keep_beat() { if (keep.running && GetTickCount() - keep_wrote >= KEEP_EVERY) keep_now(); }

/* From main.qml: host/page.def */
extern "C" void keep_lap(int number, int lap, int total)
{
  if (keep.count == KEEP_LAPS) {
    for (int i = 1; i < KEEP_LAPS; i++) keep.laps[i - 1] = keep.laps[i];
    keep.count--;
  }
  KeepLap l = { number, lap, total };
  keep.laps[keep.count++] = l;
}
extern "C" void keep_change(int running, int elapsed, int at)
{
  if (!running && !elapsed) keep.count = 0;              /* Reset */
  keep.running = running != 0; keep.elapsed = elapsed; keep.at = (DWORD)at;
  keep_write();
}

/* true: there is something to give back */
static bool keep_load()
{
  static Keep other;
  bool a = keep_read(0, keep), b = keep_read(1, other);
  if (b && (!a || (int)(other.turn - keep.turn) > 0)) keep = other;
  if (!a && !b) { memset(&keep, 0, sizeof keep); return false; }
  if (keep.running) {
    int began = keep_began(), off = began - keep.began;
    if (began && keep.began && off <= KEEP_SAME && off >= -KEEP_SAME && (int)(GetTickCount() - keep.at) >= 0) keep_count();
    else keep.running = 0;
  }
  ihu_log(L"[keep] given back: %d ms, %d laps, %s", keep.elapsed, keep.count, keep.running ? L"running" : L"stopped");
  return keep.running || keep.elapsed || keep.count;
}

/* ---- the moments (tile.h) ---- */

/* The app's clock. The unit's time of day may be corrected while a stopwatch runs; this one only counts on. */
static void clock() { tile_set("tick", (int)GetTickCount()); }

extern "C" void on_start(void)
{
  if (!keep_load()) return;
  /* What main.qml had told before the app was ended. `back` comes last: it takes the rest over. */
  clock();
  for (int i = 0; i < keep.count; i++) {
    tile_set("backLap", keep.laps[i].lap);
    tile_set("backTotal", keep.laps[i].total);
    tile_set("backNumber", keep.laps[i].number);         /* adds it to the list */
  }
  if (keep.running) { keep_count(); tile_set("tick", (int)keep.at); }
  tile_set("backElapsed", keep.elapsed);
  tile_set("back", keep.running ? 2 : 1);
}
extern "C" void on_beat(void)
{
  static unsigned beats;
  if (++beats % 50 == 0) keep_beat();                    /* once a second */
  if (tile_shown()) clock();
}
extern "C" void on_shown(int shown) { if (shown) clock(); else keep_now(); }
extern "C" void on_end(void) { keep_now(); }
