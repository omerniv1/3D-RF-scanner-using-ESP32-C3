/*
 * rf_scanner.ino - lists nearby 2.4 GHz Wi-Fi access points over USB serial.
 *
 * Output, one line per access point per scan:
 *   SSID,BSSID,RSSI,CHANNEL
 * An SSID may itself contain commas, so read the last three fields from the right.
 *
 * Arduino IDE: board "ESP32C3 Dev Module", USB CDC On Boot "Enabled".
 */
#include <WiFi.h>

static const uint32_t BAUD_RATE      = 115200;
static const uint32_t MS_PER_CHANNEL = 300;    // access points normally beacon about every 100 ms
static const uint32_t PAUSE_MS       = 200;

// Control characters in a network name would break the one-line-per-network format.
static String printableSsid(const String& ssid) {
  String out;
  for (size_t i = 0; i < ssid.length(); i++) {
    const uint8_t c = static_cast<uint8_t>(ssid[i]);
    out += (c < 0x20 || c == 0x7F) ? '?' : ssid[i];
  }
  return out;
}

void setup() {
  Serial.begin(BAUD_RATE);
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  Serial.println("STARTING RF SCANNER");
  Serial.println("DATA_FORMAT: SSID,BSSID,RSSI,CHANNEL");
}

void loop() {
  // Blocking, include hidden networks, passive (listens for beacons, sends no probes).
  const int found = WiFi.scanNetworks(false, true, true, MS_PER_CHANNEL);
  if (found < 0) {
    Serial.printf("ERROR: scan failed with code %d\n", found);
  }
  for (int i = 0; i < found; i++) {
    Serial.printf("%s,%s,%d,%d\n", printableSsid(WiFi.SSID(i)).c_str(), WiFi.BSSIDstr(i).c_str(),
                  static_cast<int>(WiFi.RSSI(i)), static_cast<int>(WiFi.channel(i)));
  }
  WiFi.scanDelete();
  delay(PAUSE_MS);
}
