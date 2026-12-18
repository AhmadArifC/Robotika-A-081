
//**************************************
// ROBOT BELA NEGARA BNU GEN 2
// ESP32 Arduino Core 3.x
//**************************************

char myData = 0;

// Motor Kiri
int motor1Pin1 = 22;
int motor1Pin2 = 23;
int enable1Pin = 21;

// Motor Kanan
int motor2Pin1 = 17;
int motor2Pin2 = 18;
int enable2Pin = 16;

// Setting PWM
const int freq = 30000;
const int resolution = 8;
const int dutyCycle = 215;

void setup() {
  Serial.begin(115200);

  // Mengatur pin motor sebagai OUTPUT
  pinMode(motor1Pin1, OUTPUT);
  pinMode(motor1Pin2, OUTPUT);

  pinMode(motor2Pin1, OUTPUT);
  pinMode(motor2Pin2, OUTPUT);

  // Konfigurasi PWM ESP32 Core 3.x
  bool pwm1 = ledcAttach(enable1Pin, freq, resolution);
  bool pwm2 = ledcAttach(enable2Pin, freq, resolution);

  if (!pwm1 || !pwm2) {
    Serial.println("Gagal mengatur PWM!");
    while (true) {
      delay(1000);
    }
  }

  // Kondisi awal: motor berhenti
  digitalWrite(motor1Pin1, LOW);
  digitalWrite(motor1Pin2, LOW);
  digitalWrite(motor2Pin1, LOW);
  digitalWrite(motor2Pin2, LOW);

  ledcWrite(enable1Pin, 0);
  ledcWrite(enable2Pin, 0);

  Serial.println("Robot siap menerima perintah!");
}

//**************************************
// LOOP UTAMA
//**************************************

void loop() {

  // Membaca data hanya jika tersedia
  if (Serial.available() > 0) {
    myData = Serial.read();

    //**************************************
    // 1 = ROBOT MAJU
    //**************************************
    if (myData == '1') {

      Serial.println("Robot Maju !!!");

      digitalWrite(motor1Pin1, HIGH);
      digitalWrite(motor1Pin2, LOW);

      digitalWrite(motor2Pin1, HIGH);
      digitalWrite(motor2Pin2, LOW);

      ledcWrite(enable1Pin, dutyCycle);
      ledcWrite(enable2Pin, dutyCycle);
    }

    //**************************************
    // 2 = BELOK KIRI
    //**************************************
    else if (myData == '2') {

      Serial.println("Robot Belok Kiri !!!");

      digitalWrite(motor1Pin1, LOW);
      digitalWrite(motor1Pin2, HIGH);

      digitalWrite(motor2Pin1, HIGH);
      digitalWrite(motor2Pin2, LOW);

      ledcWrite(enable1Pin, dutyCycle);
      ledcWrite(enable2Pin, dutyCycle);

      delay(200);
    }

    //**************************************
    // 3 = BELOK KANAN
    //**************************************
    else if (myData == '3') {

      Serial.println("Robot Belok Kanan !!!");

      digitalWrite(motor1Pin1, HIGH);
      digitalWrite(motor1Pin2, LOW);

      digitalWrite(motor2Pin1, LOW);
      digitalWrite(motor2Pin2, HIGH);

      ledcWrite(enable1Pin, dutyCycle);
      ledcWrite(enable2Pin, dutyCycle);

      delay(200);
    }

    //**************************************
    // 4 = ROBOT MUNDUR
    //**************************************
    else if (myData == '4') {

      Serial.println("Robot Mundur !!!");

      digitalWrite(motor1Pin1, LOW);
      digitalWrite(motor1Pin2, HIGH);

      digitalWrite(motor2Pin1, LOW);
      digitalWrite(motor2Pin2, HIGH);

      ledcWrite(enable1Pin, dutyCycle);
      ledcWrite(enable2Pin, dutyCycle);
    }

    //**************************************
    // 5 = BERHENTI LALU BELOK KIRI
    //**************************************
    else if (myData == '5') {

      Serial.println("Robot Berhenti lalu belok kiri !!!");

      // Berhenti
      digitalWrite(motor1Pin1, LOW);
      digitalWrite(motor1Pin2, LOW);

      digitalWrite(motor2Pin1, LOW);
      digitalWrite(motor2Pin2, LOW);

      ledcWrite(enable1Pin, 0);
      ledcWrite(enable2Pin, 0);

      delay(200);

      // Belok kiri
      digitalWrite(motor1Pin1, LOW);
      digitalWrite(motor1Pin2, HIGH);

      digitalWrite(motor2Pin1, HIGH);
      digitalWrite(motor2Pin2, LOW);

      ledcWrite(enable1Pin, dutyCycle);
      ledcWrite(enable2Pin, dutyCycle);

      delay(200);
    }

    //**************************************
    // 0 = ROBOT BERHENTI
    //**************************************
    else if (myData == '0') {

      Serial.println("Robot Berhenti !!!");

      digitalWrite(motor1Pin1, LOW);
      digitalWrite(motor1Pin2, LOW);

      digitalWrite(motor2Pin1, LOW);
      digitalWrite(motor2Pin2, LOW);

      ledcWrite(enable1Pin, 0);
      ledcWrite(enable2Pin, 0);
    }
  }
}
