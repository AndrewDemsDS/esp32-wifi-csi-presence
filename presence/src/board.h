#pragma once
#include <Arduino.h>
// Board start-up and screen, copied from the Lab 5 LabSupport.cpp (beginBoard, screen).
void beginBoard();
void screen(const String& a, const String& b, const String& c,
            const String& d, const String& e, const String& f);
