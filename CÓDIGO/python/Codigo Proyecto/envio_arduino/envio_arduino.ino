#include <stdio.h>
#include <math.h>
#include <Arduino.h>
float data;
char c[20];
float i;
float k = 3.33;
void setup() 
{
  // put your setup code here, to run once:
  Serial.begin(9600);
  pinMode(14, INPUT);
}

void loop() 
{
  // put your main code here, to run repeatedly:
  //dtostrf(k, 3, 2, c);
  //Serial.println(k);  // Imprime la cadena formateada
  delay(100);

  dtostrf(3.33, 2, 2,c );  // Formatea valor1 con 2 dígitos en total y 2 decimales

  dtostrf(4.44, 2, 2, c + strlen(c));  // Concatena c al final de resultado
  
  Serial.println(c);
}
