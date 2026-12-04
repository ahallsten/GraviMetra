/*
  coil_winder_fw.ino  -  GraviMetra EMFC coil-winding jig controller (original code, MIT like the repo).

  Hardware: Arduino Uno R3 + CNC Shield V3, two step-stick drivers (TMC2209 standalone, A4988 or DRV8825),
  12 V from the current-limited bench supply.
    Mandrel motor  = shield X axis : STEP D2, DIR D5
    Traverse motor = shield Y axis : STEP D3, DIR D6   (T8 lead screw, lead 2 mm by default)
    Driver enable  = D8 (active low, shared)
    Buttons (to GND, internal pull-ups) on the shield's control header:
      A2 "Resume/Cycle start" = START / RESUME
      A1 "Feed hold"          = PAUSE (ramped stop, motors keep holding)
      A0 "Abort"              = STOP  (ramped stop, ends the coil)
    Optional: D11 (Z limit) = 1-pulse/rev slot sensor for counting hand-cranked turns (motors disabled).
  Emergency stop = switch off the bench supply output (removes all motion independently of this code).

  What it does: counts turns by mandrel steps (exact), ramps speed, pauses/resumes, jogs, gears the traverse
  to the mandrel with an exact integer ratio (ribbon pitch per revolution = wires x wire OD), reverses at the
  cheeks with a dwell and backlash take-up, pauses after the test section / at the mid-check / optionally at
  every layer, and stops exactly at the target turn count. Status lines on Serial at 115200 baud.

  Serial commands (one per line):
    ?            status + parameters             s  start / resume          p  pause       x  stop
    n <turns>    target turns (default 292)      v <rpm>  speed             a <rpm/s> ramp
    w <mm>       winding width (cheek to cheek)  d <mm>   wire OD (measured) k <n> wires in hand
    l <mm>       lead-screw lead                 r <deg>  reversal dwell    b <um> backlash
    t <layers>   pause after this layer (test section, 0 = off)   m <layers> mid-check pause (0 = off)
    L            toggle pause at every layer     + / -    pitch trim +/-0.2 % (live)
    z            zero here: traverse = 0 (first wire at the near cheek), turns = 0, layer = 1, direction +
    j <deg>      jog mandrel forward with the traverse following (turns counted)
    J <deg>      jog mandrel only (+/-; turns counted, traverse does not move)
    T <um>       jog traverse only (+/-)
    R <rpm>      rotisserie: rotate continuously for the epoxy gel (x stops it)
    e            toggle motor enable (disable to hand-crank the mandrel)
    c            restore the last checkpoint after a reset (only if nothing was moved)
  Note: opening the serial monitor resets an Uno. The firmware writes a checkpoint (CRC-protected) at every
  pause, stop and layer reversal so a reset mid-coil can be recovered with 'c'.
*/
#include <Arduino.h>
#include <avr/eeprom.h>
#include <util/delay.h>

// ------------------------------------------------------------------ parameters (defaults; serial can change them)
#define TURNS_DEFAULT      292.0f   // turns per wire (all wires in hand get the same count)
#define WIDTH_MM           7.14f    // cheek face to cheek face
#define WIRE_OD_MM         0.1245f  // MEASURE it (10 ribbon turns with calipers) and set with 'd'
#define WIRES              4        // wires in hand -> ribbon pitch = WIRES x WIRE_OD per revolution
#define STEPS_PER_REV      200      // full steps per motor revolution (1.8 deg motors)
#define MICROSTEPS_M       16       // mandrel driver microstep setting (shield jumpers)
#define MICROSTEPS_T       16       // traverse driver microstep setting
#define LEAD_MM            2.0f     // T8 x 2 single start (use 8.0 for a T8 x 8 screw)
#define RPM_DEFAULT        60.0f
#define RPM_MIN            4.0f     // start/stop speed (no ramp below this)
#define RPM_MAX            150.0f
#define ACCEL_RPM_S        30.0f
#define DWELL_DEG          180.0f   // mandrel rotation at each cheek before the traverse reverses
#define BACKLASH_UM        0.0f     // lead-nut backlash taken up during the dwell
#define TEST_LAYERS        3        // pause after this many layers: measure the OD, decide N (COIL_WINDING.md)
#define MID_LAYERS         10       // mid-winding check
#define INVERT_M_DIR       0        // set 1 if the coil top does not move toward the operator
#define INVERT_T_DIR       0        // set 1 if '+' traverse moves away from the far cheek

// ------------------------------------------------------------------ pins (CNC Shield V3 on an Uno)
#define PIN_M_STEP 2
#define PIN_T_STEP 3
#define PIN_M_DIR  5
#define PIN_T_DIR  6
#define PIN_EN     8
#define PIN_START  A2
#define PIN_PAUSE  A1
#define PIN_STOP   A0
#define PIN_HANDCOUNT 11
#define M_STEP_BIT (1 << 2)   // PORTD2
#define T_STEP_BIT (1 << 3)   // PORTD3

static const uint32_t TICK_HZ = 20000UL;          // step-generator tick
static const long S_M = (long)STEPS_PER_REV * MICROSTEPS_M;
static const long S_T = (long)STEPS_PER_REV * MICROSTEPS_T;

// ------------------------------------------------------------------ settings
struct Settings {
  float turns, width_mm, od_mm, lead_mm, rpm, accel, dwell_deg, backlash_um, trim;
  uint8_t wires, test_layers, mid_layers, layer_pause;
};
static Settings cfg = {TURNS_DEFAULT, WIDTH_MM, WIRE_OD_MM, LEAD_MM, RPM_DEFAULT, ACCEL_RPM_S, DWELL_DEG,
                       BACKLASH_UM, 1.0f, WIRES, TEST_LAYERS, MID_LAYERS, 0};

// ------------------------------------------------------------------ ISR shared state
volatile uint32_t g_vel = 0;        // mandrel steps per tick, Q16
volatile uint32_t g_phase = 0;
volatile int32_t  g_mpos = 0;       // mandrel microsteps since zero (turn counter)
volatile int32_t  g_mtarget = 0;    // stop exactly here (when g_bounded)
volatile int8_t   g_mdir = 1;
volatile uint8_t  g_run = 0, g_bounded = 1, g_sync = 1, g_done = 0;
volatile int32_t  g_tpos = 0, g_thi = 0;   // traverse microsteps; reverses at 0 and g_thi
volatile int8_t   g_tdir = 1;
volatile uint32_t g_acc = 0, g_num = 0, g_den = 1;   // exact gearing: traverse step when acc passes den
volatile int32_t  g_dwell = 0, g_dwell_steps = 0;
volatile int16_t  g_bl_rem = 0, g_bl_steps = 0;
volatile uint16_t g_layer = 1;
volatile uint8_t  g_ev_layer = 0, g_dir_dirty = 0;
volatile int32_t  g_tjog = 0;       // decoupled traverse jog steps remaining (signed)

enum State : uint8_t { IDLE, RUNNING, PAUSING, PAUSED, STOPPING, DONE, ROTISSERIE };
static State st = IDLE;
static float v_now = 0, v_target = 0;     // mandrel steps/s
static bool motors_on = true;
static uint8_t pause_reason = 0;          // 1 user, 2 test section, 3 mid-check, 4 layer
static float rot_rpm = 5.0f;              // rotisserie speed (separate from the winding speed)

static inline void write_dirs() {
  digitalWrite(PIN_M_DIR, ((g_mdir > 0) ^ INVERT_M_DIR) ? HIGH : LOW);
  digitalWrite(PIN_T_DIR, ((g_tdir > 0) ^ INVERT_T_DIR) ? HIGH : LOW);
}

ISR(TIMER1_COMPA_vect) {
  uint8_t bits = 0;
  if (g_tjog != 0) {                      // decoupled traverse jog: one step per tick at most
    bits |= T_STEP_BIT;
    if (g_tjog > 0) { g_tjog--; g_tpos++; } else { g_tjog++; g_tpos--; }
  } else if (g_run) {
    g_phase += g_vel;
    if (g_phase >= 0x10000UL) {
      g_phase -= 0x10000UL;
      if (g_bounded && g_mpos == g_mtarget) {
        g_run = 0; g_done = 1;
      } else {
        bits |= M_STEP_BIT;
        g_mpos += g_mdir;
        if (g_sync && g_mdir > 0) {
          if (g_dwell > 0) {
            g_dwell--;
            if (g_bl_rem > 0) { g_bl_rem--; bits |= T_STEP_BIT; }   // take up nut backlash, carriage still
          } else {
            g_acc += g_num;
            if (g_acc >= g_den) {
              g_acc -= g_den;
              bits |= T_STEP_BIT;
              g_tpos += g_tdir;
              if ((g_tdir > 0 && g_tpos >= g_thi) || (g_tdir < 0 && g_tpos <= 0)) {
                g_tdir = -g_tdir; g_dir_dirty = 1;
                g_dwell = g_dwell_steps; g_bl_rem = g_bl_steps;
                g_layer++; g_ev_layer = 1;
              }
            }
          }
        }
      }
    }
  }
  if (bits) {
    PORTD |= bits;
    _delay_us(3);                         // >= 1.9 us pulse for DRV8825
    PORTD &= ~bits;
  }
  if (g_dir_dirty) {                      // after the pulse: hold time ok, >= 50 us setup before the next one
    g_dir_dirty = 0;
    if (((g_tdir > 0) ^ INVERT_T_DIR)) PORTD |= (1 << 6); else PORTD &= ~(1 << 6);
  }
}

// ------------------------------------------------------------------ helpers
static uint32_t vel_q16(float steps_s) { return (uint32_t)(steps_s * 65536.0f / TICK_HZ); }
static float rpm_to_sps(float rpm) { return rpm * S_M / 60.0f; }

static void recompute_gearing(bool keep_pos) {
  // pitch and lead in units of 10 nm keep num/den within uint32 for lead <= 8 mm
  uint32_t pitch10 = (uint32_t)(cfg.wires * cfg.od_mm * cfg.trim * 1.0e5f + 0.5f);
  uint32_t lead10 = (uint32_t)(cfg.lead_mm * 1.0e5f + 0.5f);
  float ribbon_mm = cfg.wires * cfg.od_mm;
  float travel_mm = cfg.width_mm - ribbon_mm;
  if (travel_mm < 0) travel_mm = 0;
  int32_t thi = (int32_t)(travel_mm / cfg.lead_mm * S_T + 0.5f);
  int32_t dw = (int32_t)(cfg.dwell_deg / 360.0f * S_M + 0.5f);
  int16_t bl = (int16_t)(cfg.backlash_um / 1000.0f / cfg.lead_mm * S_T + 0.5f);
  noInterrupts();
  g_num = pitch10 * (uint32_t)S_T;
  g_den = lead10 * (uint32_t)S_M;
  if (!keep_pos) g_acc = 0;
  g_thi = thi; g_dwell_steps = dw; g_bl_steps = bl;
  interrupts();
}

static int32_t turns_to_steps(float t) { return (int32_t)(t * S_M + (t >= 0 ? 0.5f : -0.5f)); }

static void set_enable(bool on) { motors_on = on; digitalWrite(PIN_EN, on ? LOW : HIGH); }

// checkpoint: versioned, CRC-protected, written at pause/stop/layer reversal
struct Checkpoint { uint16_t magic, version; int32_t mpos, tpos, mtarget; int8_t tdir; uint16_t layer; uint32_t acc; Settings s; uint16_t crc; };
static const uint16_t CP_MAGIC = 0xC01Du, CP_VERSION = 1;
static uint16_t crc16(const uint8_t *p, size_t n) {
  uint16_t c = 0xFFFF;
  while (n--) { c ^= (uint16_t)(*p++) << 8; for (uint8_t i = 0; i < 8; i++) c = (c & 0x8000) ? (c << 1) ^ 0x1021 : (c << 1); }
  return c;
}
static void save_checkpoint() {
  Checkpoint cp;
  noInterrupts();
  cp.mpos = g_mpos; cp.tpos = g_tpos; cp.mtarget = g_mtarget; cp.tdir = g_tdir; cp.layer = g_layer; cp.acc = g_acc;
  interrupts();
  cp.magic = CP_MAGIC; cp.version = CP_VERSION; cp.s = cfg;
  cp.crc = crc16((const uint8_t *)&cp, sizeof(cp) - sizeof(cp.crc));
  eeprom_update_block(&cp, (void *)0, sizeof(cp));      // update = only changed bytes are written
}
static bool load_checkpoint(Checkpoint &cp) {
  eeprom_read_block(&cp, (const void *)0, sizeof(cp));
  return cp.magic == CP_MAGIC && cp.version == CP_VERSION &&
         cp.crc == crc16((const uint8_t *)&cp, sizeof(cp) - sizeof(cp.crc));
}

static void print_status() {
  noInterrupts();
  int32_t mp = g_mpos, tp = g_tpos, mt = g_mtarget; uint16_t ly = g_layer; int8_t td = g_tdir;
  interrupts();
  static const char *names[] = {"IDLE", "RUN", "PAUSING", "PAUSED", "STOPPING", "DONE", "ROTISSERIE"};
  Serial.print(names[st]);
  Serial.print(F(" turns ")); Serial.print((float)mp / S_M, 2);
  Serial.print('/'); Serial.print((float)mt / S_M, 1);
  Serial.print(F(" layer ")); Serial.print(ly);
  Serial.print(F(" rpm ")); Serial.print(v_now * 60.0f / S_M, 1);
  Serial.print(F(" trav_mm ")); Serial.print((float)tp * cfg.lead_mm / S_T, 4);
  Serial.print(td > 0 ? F(" +") : F(" -"));
  Serial.print(F(" trim ")); Serial.print((cfg.trim - 1.0f) * 100.0f, 1); Serial.print('%');
  if (!motors_on) Serial.print(F(" MOTORS OFF"));
  Serial.println();
}

static void print_params() {
  Serial.print(F("turns ")); Serial.print(cfg.turns, 1);
  Serial.print(F(" width ")); Serial.print(cfg.width_mm, 3);
  Serial.print(F(" od ")); Serial.print(cfg.od_mm, 4);
  Serial.print(F(" wires ")); Serial.print(cfg.wires);
  Serial.print(F(" pitch ")); Serial.print(cfg.wires * cfg.od_mm * cfg.trim, 4);
  Serial.print(F(" turns/layer ~")); Serial.print((cfg.width_mm - cfg.wires * cfg.od_mm) / (cfg.wires * cfg.od_mm * cfg.trim) + cfg.dwell_deg / 360.0f, 2);
  Serial.print(F(" lead ")); Serial.print(cfg.lead_mm, 2);
  Serial.print(F(" rpm ")); Serial.print(cfg.rpm, 0);
  Serial.print(F(" accel ")); Serial.print(cfg.accel, 0);
  Serial.print(F(" dwell ")); Serial.print(cfg.dwell_deg, 0);
  Serial.print(F(" backlash_um ")); Serial.print(cfg.backlash_um, 0);
  Serial.print(F(" test_layers ")); Serial.print(cfg.test_layers);
  Serial.print(F(" mid_layers ")); Serial.print(cfg.mid_layers);
  Serial.print(F(" layer_pause ")); Serial.println(cfg.layer_pause);
}

// ------------------------------------------------------------------ motion requests
static void start_motion(int32_t target, bool bounded, bool sync, int8_t mdir) {
  if (!motors_on) set_enable(true);
  noInterrupts();
  g_mtarget = target; g_bounded = bounded; g_sync = sync; g_mdir = mdir; g_done = 0; g_phase = 0;
  interrupts();
  write_dirs();
  delayMicroseconds(10);
  v_now = rpm_to_sps(RPM_MIN);
  noInterrupts(); g_vel = vel_q16(v_now); g_run = 1; interrupts();
}

static void request_pause(uint8_t reason) {
  if (st == RUNNING || st == ROTISSERIE) { st = (reason == 0xFF) ? STOPPING : PAUSING; pause_reason = reason; }
}

static void resume() {
  if (st == PAUSED || st == IDLE) {
    noInterrupts(); int32_t left = g_mtarget - g_mpos; interrupts();
    if (left <= 0) { Serial.println(F("target reached; set 'n' higher to continue")); return; }
    start_motion(g_mtarget, true, true, 1);
    st = RUNNING;
    Serial.println(F("running"));
  }
}

static void jog_mandrel(float deg, bool sync) {
  if (st != IDLE && st != PAUSED && st != DONE) { Serial.println(F("pause first")); return; }
  int32_t d = (int32_t)(deg / 360.0f * S_M);
  if (d == 0) return;
  noInterrupts(); int32_t tgt = g_mpos + d; interrupts();
  start_motion(tgt, true, sync && d > 0, d > 0 ? 1 : -1);
  State prev = st;
  while (true) { noInterrupts(); bool r = g_run; interrupts(); if (!r) break; }
  noInterrupts(); g_mdir = 1; interrupts(); write_dirs();
  st = prev; v_now = 0;
  print_status();
}

static void jog_traverse(float um) {
  if (st != IDLE && st != PAUSED && st != DONE) { Serial.println(F("pause first")); return; }
  int32_t steps = (int32_t)(um / 1000.0f / cfg.lead_mm * S_T);
  if (!motors_on) set_enable(true);
  digitalWrite(PIN_T_DIR, ((steps > 0) ^ INVERT_T_DIR) ? HIGH : LOW);
  delayMicroseconds(10);
  int32_t n = steps;
  while (n != 0) {                        // slow, ~2 kHz, through the ISR one step at a time
    noInterrupts(); g_tjog = (n > 0) ? 1 : -1; interrupts();
    while (true) { noInterrupts(); bool busy = (g_tjog != 0); interrupts(); if (!busy) break; }
    n += (n > 0) ? -1 : 1;
    delayMicroseconds(400);
  }
  write_dirs();
  print_status();
}

// ------------------------------------------------------------------ serial
static char line[40];
static uint8_t llen = 0;

static void handle_line(char *s) {
  char c = s[0];
  float v = atof(s + 1);
  switch (c) {
    case '?': print_status(); print_params(); break;
    case 's': resume(); break;
    case 'p': request_pause(1); break;
    case 'x': request_pause(0xFF); break;
    case 'n': cfg.turns = v; noInterrupts(); g_mtarget = turns_to_steps(v); interrupts(); print_params(); break;
    case 'v': if (v >= RPM_MIN && v <= RPM_MAX) cfg.rpm = v; print_params(); break;
    case 'a': if (v > 0) cfg.accel = v; print_params(); break;
    case 'w': if (v > 0) { cfg.width_mm = v; recompute_gearing(true); } print_params(); break;
    case 'd': if (v > 0.03f && v < 1.0f) { cfg.od_mm = v; recompute_gearing(true); } print_params(); break;
    case 'k': if (v >= 1 && v <= 8) { cfg.wires = (uint8_t)v; recompute_gearing(true); } print_params(); break;
    case 'l': if (v > 0.5f && v <= 8.0f) { cfg.lead_mm = v; recompute_gearing(false); } print_params(); break;
    case 'r': if (v >= 0 && v <= 720) { cfg.dwell_deg = v; recompute_gearing(true); } print_params(); break;
    case 'b': if (v >= 0 && v <= 500) { cfg.backlash_um = v; recompute_gearing(true); } print_params(); break;
    case 't': cfg.test_layers = (uint8_t)v; print_params(); break;
    case 'm': cfg.mid_layers = (uint8_t)v; print_params(); break;
    case 'L': cfg.layer_pause = !cfg.layer_pause; print_params(); break;
    case '+': cfg.trim *= 1.002f; recompute_gearing(true); print_status(); break;
    case '-': cfg.trim /= 1.002f; recompute_gearing(true); print_status(); break;
    case 'z':
      if (st == RUNNING || st == ROTISSERIE) { Serial.println(F("pause first")); break; }
      noInterrupts(); g_mpos = 0; g_tpos = 0; g_tdir = 1; g_layer = 1; g_acc = 0; g_dwell = 0; g_bl_rem = 0;
      g_mtarget = turns_to_steps(cfg.turns); interrupts();
      write_dirs(); st = IDLE; cfg.trim = 1.0f; recompute_gearing(false);
      Serial.println(F("zeroed: traverse 0 at the near cheek, turns 0, layer 1"));
      break;
    case 'j': jog_mandrel(v, true); break;
    case 'J': jog_mandrel(v, false); break;
    case 'T': jog_traverse(v); break;
    case 'R':
      if (st == IDLE || st == PAUSED || st == DONE) {
        rot_rpm = constrain(v, RPM_MIN, 20.0f);
        start_motion(0, false, false, 1); st = ROTISSERIE;
        Serial.println(F("rotisserie (turn count not meaningful); x to stop"));
      }
      break;
    case 'e':
      if (st == RUNNING || st == ROTISSERIE) { Serial.println(F("pause first")); break; }
      set_enable(!motors_on); Serial.println(motors_on ? F("motors ON") : F("motors OFF (hand crank)")); break;
    case 'c': {
      Checkpoint cp;
      if (st == RUNNING) { Serial.println(F("pause first")); break; }
      if (load_checkpoint(cp)) {
        cfg = cp.s; recompute_gearing(false);
        noInterrupts(); g_mpos = cp.mpos; g_tpos = cp.tpos; g_mtarget = cp.mtarget; g_tdir = cp.tdir; g_layer = cp.layer; g_acc = cp.acc; interrupts();
        write_dirs(); st = PAUSED; Serial.println(F("checkpoint restored")); print_status();
      } else Serial.println(F("no valid checkpoint"));
      break; }
    default: Serial.println(F("? for help")); break;
  }
}

static void poll_serial() {
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\r') continue;
    if (ch == '\n' || llen >= sizeof(line) - 1) {
      line[llen] = 0;
      if (llen) handle_line(line);
      llen = 0;
    } else if (llen == 0 && (ch == '+' || ch == '-')) {
      line[0] = ch; line[1] = 0; handle_line(line);    // live trim without Enter
    } else line[llen++] = ch;
  }
}

// ------------------------------------------------------------------ buttons (debounced, active low)
struct Btn { uint8_t pin, stable, last; uint32_t t; };
static Btn btns[3] = {{PIN_START, 1, 1, 0}, {PIN_PAUSE, 1, 1, 0}, {PIN_STOP, 1, 1, 0}};
static int8_t poll_buttons() {
  for (uint8_t i = 0; i < 3; i++) {
    uint8_t r = digitalRead(btns[i].pin);
    if (r != btns[i].last) { btns[i].last = r; btns[i].t = millis(); }
    if (millis() - btns[i].t > 25 && r != btns[i].stable) {
      btns[i].stable = r;
      if (r == LOW) return i;
    }
  }
  return -1;
}

// ------------------------------------------------------------------ setup / loop
void setup() {
  pinMode(PIN_M_STEP, OUTPUT); pinMode(PIN_T_STEP, OUTPUT);
  pinMode(PIN_M_DIR, OUTPUT); pinMode(PIN_T_DIR, OUTPUT);
  pinMode(PIN_EN, OUTPUT); set_enable(true);
  pinMode(PIN_START, INPUT_PULLUP); pinMode(PIN_PAUSE, INPUT_PULLUP); pinMode(PIN_STOP, INPUT_PULLUP);
  pinMode(PIN_HANDCOUNT, INPUT_PULLUP);
  Serial.begin(115200);
  recompute_gearing(false);
  noInterrupts();
  g_mtarget = turns_to_steps(cfg.turns);
  TCCR1A = 0; TCCR1B = (1 << WGM12) | (1 << CS10);     // CTC, no prescaler
  OCR1A = (uint16_t)(F_CPU / TICK_HZ - 1);
  TIMSK1 = (1 << OCIE1A);
  interrupts();
  write_dirs();
  Serial.println(F("GraviMetra coil winder. '?' for status. Zero with 'z' at the near cheek, then 's'."));
  Checkpoint cp;
  if (load_checkpoint(cp)) {
    Serial.print(F("checkpoint found: turns ")); Serial.print((float)cp.mpos / S_M, 2);
    Serial.print(F(" layer ")); Serial.print(cp.layer); Serial.println(F(" -> 'c' restores it"));
  }
  print_params();
}

void loop() {
  static uint32_t t_ramp = 0, t_stat = 0;
  static uint8_t hc_last = 1;
  static long hand_turns = 0;
  poll_serial();
  int8_t b = poll_buttons();
  if (b == 0) resume();
  else if (b == 1) request_pause(1);
  else if (b == 2) request_pause(0xFF);

  // layer events from the ISR: checkpoint, scheduled pauses
  if (g_ev_layer) {
    g_ev_layer = 0;
    noInterrupts(); uint16_t ly = g_layer; interrupts();
    save_checkpoint();
    uint16_t done_layers = ly - 1;
    if (cfg.test_layers && done_layers == cfg.test_layers) request_pause(2);
    else if (cfg.mid_layers && done_layers == cfg.mid_layers) request_pause(3);
    else if (cfg.layer_pause) request_pause(4);
  }

  // ramp at 500 Hz
  uint32_t now = millis();
  if (now - t_ramp >= 2) {
    float dt = (now - t_ramp) * 1e-3f;
    t_ramp = now;
    float a = rpm_to_sps(cfg.accel), vmin = rpm_to_sps(RPM_MIN);
    noInterrupts(); bool run = g_run; int32_t left = g_mtarget - g_mpos; bool bounded = g_bounded; interrupts();
    if (st == RUNNING || st == ROTISSERIE) {
      v_target = rpm_to_sps(st == ROTISSERIE ? rot_rpm : cfg.rpm);
      if (bounded && st == RUNNING) {
        float d_stop = v_now * v_now / (2 * a);
        if ((float)left <= d_stop + 0.02f * S_M) v_target = vmin;   // arrive at the target at the minimum speed
      }
    } else if (st == PAUSING || st == STOPPING) {
      v_target = 0;
    }
    if (run) {
      if (v_now < v_target) v_now = min(v_target, v_now + a * dt);
      else if (v_now > v_target) v_now = max(v_target, v_now - a * dt);
      if ((st == PAUSING || st == STOPPING) && v_now <= vmin) {
        noInterrupts(); g_run = 0; interrupts();
      }
      if (v_now < vmin && st != PAUSING && st != STOPPING) v_now = vmin;
      noInterrupts(); g_vel = vel_q16(v_now); interrupts();
    }
    noInterrupts(); run = g_run; interrupts();
    if (!run) {
      if (st == PAUSING) {
        st = PAUSED; v_now = 0; save_checkpoint();
        static const char *why[] = {"", "paused", "TEST SECTION done: measure the OD at 3 angles, set N ('n'), then 's'",
                                    "MID-CHECK: measure the OD, confirm N, then 's'", "layer pause"};
        Serial.println(why[pause_reason < 5 ? pause_reason : 1]);
        print_status();
      } else if (st == STOPPING) {
        st = DONE; v_now = 0; save_checkpoint(); Serial.println(F("stopped")); print_status();
      } else if (st == RUNNING && g_done) {
        st = DONE; v_now = 0; save_checkpoint();
        Serial.println(F("TARGET REACHED: secure the finish leads before releasing tension")); print_status();
      }
    }
  }

  // hand-crank turn counting (motors off, optional slot sensor on D11)
  if (!motors_on) {
    uint8_t h = digitalRead(PIN_HANDCOUNT);
    if (h == LOW && hc_last == HIGH) { hand_turns++; Serial.print(F("hand turns ")); Serial.println(hand_turns); }
    hc_last = h;
  }

  if ((st == RUNNING || st == ROTISSERIE) && now - t_stat >= 500) { t_stat = now; print_status(); }
}
