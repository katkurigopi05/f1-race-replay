#pragma once
#include "session.hpp"

namespace f1 {

/** Colours of one car, as 0xRRGGBB. */
struct Livery {
  uint32_t paint, trim, accent, helmet;
};

/**
 * The team's own colour from the timing data, plus a second and third colour that suit the team,
 * and a helmet that tells team mates apart. The same choices as src/web/static/liveries.js.
 * @param index place in the driver list
 */
Livery liveryFor(const Driver& driver, size_t index);

}  // namespace f1
