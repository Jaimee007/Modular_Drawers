// Which SENSE pin looks at which face of the drawer module.
//
// THIS IS THE ONLY PLACE WHERE LEFT AND RIGHT ARE SWAPPED.
//
// The PCB is mounted facing the back of the frame. Seen from the front of the
// drawer unit, J1 (SENSE_L in the schematic) is on the RIGHT and J2 (SENSE_R)
// is on the LEFT. Up and down are not affected.
//
//   Face, from the front   Connector   Schematic net   Pin
//   BUS_FACE_LEFT          J2          SENSE_R         PA2
//   BUS_FACE_RIGHT         J1          SENSE_L         PA1
//   BUS_FACE_UP            J3          SENSE_U         PD2
//   BUS_FACE_DOWN          J4          SENSE_D         PD3
//
// Everything outside this file, including the bus and the base, uses the face
// numbers of bus.h, which are already seen from the front. Do not swap again.
//
// The pairing jumpers are not connectors: JP7 means "my drawer continues to the
// left, seen from the front", so it is not swapped.
//
// See docs/02_diseno_hardware.md section 9.1.
#ifndef FACES_H
#define FACES_H

#include "ch32fun.h"

#include "bus.h"

static const uint8_t FACE_SENSE_PINS[BUS_FACE_COUNT] = {
    [BUS_FACE_LEFT]  = PA2, // J2
    [BUS_FACE_RIGHT] = PA1, // J1
    [BUS_FACE_UP]    = PD2, // J3
    [BUS_FACE_DOWN]  = PD3, // J4
};

#endif // FACES_H
