/* Stands in for matter_bridge.cpp in the build check (Matter is a later step).
 * Keeps the last outputs so the linker cannot drop the chain that produces them. */
#include <string.h>

#include "app.h"

volatile rf_outputs_t rf_last_outputs;

void rf_matter_publish(const rf_outputs_t *out)
{
    memcpy((void *)&rf_last_outputs, out, sizeof(*out));
}
