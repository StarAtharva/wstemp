#ifndef MY_SERVER_CALLBACKS_H
#define MY_SERVER_CALLBACKS_H

#include <BLEServer.h>

extern bool deviceConnected;

class MyServerCallbacks : public BLEServerCallbacks {
public:
    void onConnect(BLEServer* pServer) {
        deviceConnected = true;
        Serial.println("Device connected");
        BLEDevice::startAdvertising();
    };

    void onDisconnect(BLEServer* pServer) {
        deviceConnected = false;
        Serial.println("Device disconnected");
    }
};

#endif // MY_SERVER_CALLBACKS_H
