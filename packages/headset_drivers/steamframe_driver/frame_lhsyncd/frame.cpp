// lhsyncd's Steam Frame side (src/headset/headset.h): the factory calibration in /persist, and lhsight (lhsight.c) in a
// child process. Runs as a systemd user service; the camera buffers come from the questlhsync_frame SteamVR driver, so
// nothing here needs root.
#define _GNU_SOURCE
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <unistd.h>

#include "headset.h"
#include "lhsight.h"
#include <string>
#include <fstream>
#include <expected>

#define XRSERVICE_JSON "/persist/xrservice.json"     // cameras: intrinsics, extrinsics to camera 0
#define DEVICE_JSON "/persist/device_config.json"    // where the head (SteamVR's HMD pose) sits against the cameras

const char *const hs_capture_name = "lhsight";

void hs_log(const char *line) {
  fprintf(stderr, "%s\n", line);  // the journal
}

void hs_init(int argc, char **argv) { (void)argc, (void)argv; }

/// Read the entire contents of a file into a string, returning an expected with the content or an error message.
static std::expected<std::string, std::string> slurp(const char *path) {
  std::ifstream file(path);
  if (!file.is_open()) {
      return std::unexpected("Failed to open file." + std::to_string(file.failbit));
  }
  std::string content((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());
  return std::expected<std::string, std::string>(content);
}

// the string value of "key" in a flat JSON file, good enough for device_config.json's top level
static void json_str(const char *json, const char *key, char *out, size_t n) {
  char k[64];
  snprintf(k, sizeof k, "\"%s\"", key);
  const char *s = json ? strstr(json, k) : NULL;
  out[0] = 0;
  if (!s || !(s = strchr(s + strlen(k), ':')) || !(s = strchr(s, '"'))) return;
  const char *e = strchr(++s, '"');
  if (e) snprintf(out, n, "%.*s", (int)(e - s), s);
}

void hs_device_info(char *serial, char *model, char *fw, size_t n) {
  auto device_info = slurp(DEVICE_JSON);
  if (!device_info) {
    snprintf(serial, n, "unknown");
  } else {
    json_str(device_info->c_str(), "device_serial_number", serial, n);
  }
  snprintf(model, n, "Steam Frame");
  fw[0] = 0;
  FILE *f = fopen("/etc/os-release", "r");
  char line[256];
  while (f && fgets(line, sizeof line, f))
    if (!strncmp(line, "BUILD_ID=", 9)) { line[strcspn(line, "\r\n")] = 0; snprintf(fw, n, "SteamOS_%s", line + 9); }
  if (f) fclose(f);
}

// both files as they are, in one JSON object: {"kind": "steam_frame", "xrservice": {...}, "device_config": {...}}
int hs_calibration(char **data, size_t *len, char *name, size_t n) {
  *data = NULL;
  *len = 0;
  auto xr_json = slurp(XRSERVICE_JSON);
  auto device_json = slurp(DEVICE_JSON);
  if (!xr_json || !device_json || xr_json->empty() || device_json->empty()) {
    snprintf(name, n, "no camera calibration (%s, %s)", XRSERVICE_JSON, DEVICE_JSON);
    return -1;
  }

  static const std::string start = "{\"kind\": \"steam_frame\", \"xrservice\": ";
  static const std::string config = ", \"device_config\": ";
  static const std::string end = "}\n";

  std::string output = start + *xr_json + config + *device_json + end;
  *data = static_cast<char *>(malloc(output.size()));
  if (!*data) {
    snprintf(name, n, "cannot allocate camera calibration");
    return -1;
  }
  memcpy(*data, output.data(), output.size());
  *len = output.size();

  snprintf(name, n, "factory/xrservice.json");
  return 0;
}

// The cameras the base stations are seen by: those xrservice.json calls "upper_left" / "upper_right" (sourceCamera), by
// their place in "cameras". The lower pair ("slam_left" / "slam_right") looks down and forward. Bit k set: camera k;
// 0 when the file doesn't say, which reads them all
static unsigned upper_cameras(void) {
  auto xr_service = slurp(XRSERVICE_JSON);
  if (!xr_service){
    // How to handle this error?
  }
  unsigned mask = 0;
  const char *s = xr_service->c_str(), *q;
  for (int k = 0; s && k < 4 && (s = strstr(s, "\"sourceCamera\"")); k++) {
    s += strlen("\"sourceCamera\"");
    if (!(q = strchr(s, ':')) || !(q = strchr(q, '"'))) break;
    if (!strncmp(q + 1, "upper", 5)) mask |= 1u << k;
  }
  return mask;
}

pid_t hs_capture_start(int out_fd, char *msg, size_t n) {
  pid_t parent = getpid(), pid = fork();
  if (pid == 0) {
    prctl(PR_SET_PDEATHSIG, SIGTERM);  // never outlive lhsyncd: it holds on to XRService's buffers
    if (getppid() != parent) _exit(1);
    signal(SIGTERM, SIG_DFL);
    signal(SIGINT, SIG_DFL);
    signal(SIGPIPE, SIG_DFL);
    dup2(out_fd, 1);
    dup2(out_fd, 2);
    for (int fd = 3; fd < 1024; fd++) close(fd);
    _exit(lhsight_main(upper_cameras()));
  }
  if (pid < 0) return -1;
  snprintf(msg, n, "lhsight started");
  return pid;
}
