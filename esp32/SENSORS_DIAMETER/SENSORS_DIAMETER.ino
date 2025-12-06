// ================= LIBRERIAS =================
#include <SD.h>

// ================= PINES =====================
const int sensorHall = 34;
const int pinTouch   = 15;
const int umbralTouch = 30;

// ================= CALIBRACIÓN HALL ==========
const float mhall = 1.75 / (2213.832 - 2122.377);
const float bhall = - mhall * 2122.377;

// ================= VARIANZA ===================
const float varhall = 6.294751 * (mhall * mhall);

// ================= KALMAN =====================
float x = 0.0;
float P = 1.0;
const float Q = 0.0001;

// ================= SD =========================
File logFile;
const int CS = 5;

// ================= CONTADOR ==================
unsigned long contadorMuestra = 0;

// ================= SETUP =====================
void setup() {
  Serial.begin(115200);
  delay(1000);

  Serial.println("Iniciando SD...");
  if (!SD.begin(CS)) {
    Serial.println("Error al iniciar SD");
    while (true);
  }
  Serial.println("SD iniciada correctamente");

  pinMode(sensorHall, INPUT);
  analogReadResolution(12);

  if (SD.exists("/datalog.csv")) {
    Serial.println("Eliminando archivo viejo...");
    SD.remove("/datalog.csv");
  }

  logFile = SD.open("/datalog.csv", FILE_APPEND);
  if (logFile) {
    logFile.println("Muestra,Tiempo(ms),HallRaw,Hall(mm),Kalman(mm)");
    logFile.close();
    Serial.println("Archivo creado con encabezado");
  }
}

// ================= LOOP ======================
void loop() {
  int touchValue = touchRead(pinTouch);
  if (touchValue < umbralTouch) {
    Serial.println("Toque capacitivo detectado, deteniendo programa...");
    while (true) delay(1000);
  }

  float lecturaHall = analogRead(sensorHall);

  // Conversión a mm
  float diameterHall = mhall * lecturaHall + bhall - 0.02;

  unsigned long tiempo = millis();
  contadorMuestra++;


  P = P + Q;
  float S = P + varhall;
  float K = P / S;
  x = x + K * (diameterHall - x);
  P = (1 - K) * P;


  Serial.print("Muestra: "); Serial.print(contadorMuestra);
  Serial.print(", Tiempo(ms): "); Serial.print(tiempo);
  Serial.print(", HallRaw: "); Serial.print(lecturaHall, 0);
  Serial.print(", Hall(mm): "); Serial.print(diameterHall, 3);
  Serial.print(", Kalman(mm): "); Serial.println(x, 3);


  logFile = SD.open("/datalog.csv", FILE_APPEND);
  if (logFile) {
    logFile.print(contadorMuestra); logFile.print(",");
    logFile.print(tiempo); logFile.print(",");
    logFile.print(lecturaHall, 0); logFile.print(",");
    logFile.print(diameterHall, 3); logFile.print(",");
    logFile.println(x, 3);
    logFile.close();
  }

  delay(200);
