#include "liveries.hpp"

#include <algorithm>
#include <array>
#include <cctype>
#include <string_view>

#include "color.hpp"

namespace f1 {

namespace {

struct Scheme {
  std::string_view team;  // part of the team's name, in lower case
  uint32_t trim, accent;
};

// Searched in this order. Colours only, no logos.
constexpr std::array kSchemes{
    Scheme{"racing bulls", 0x10182e, 0xf4f6f8},
    Scheme{"red bull", 0x0b1026, 0xffc906},
    Scheme{"ferrari", 0x141417, 0xffe500},
    Scheme{"mercedes", 0x0a0b0d, 0xc8ced4},
    Scheme{"mclaren", 0x16181c, 0x47c7fc},
    Scheme{"aston martin", 0x08201b, 0xcedc00},
    Scheme{"alpine", 0x0b1024, 0xff87bc},
    Scheme{"williams", 0x041e42, 0xf2f5f7},
    Scheme{"haas", 0x101114, 0xe6002b},
    Scheme{"sauber", 0x0e0f11, 0xf2f5f7},
    Scheme{"alfa romeo", 0x0e0f11, 0xf2f5f7},
    Scheme{"alphatauri", 0x14213d, 0xf4f6f8},
    Scheme{"toro rosso", 0x14213d, 0xe6002b},
    Scheme{"renault", 0x111214, 0xf4f6f8},
    Scheme{"racing point", 0x12284b, 0xf4f6f8},
    Scheme{"force india", 0x12284b, 0xf4f6f8},
    Scheme{"audi", 0x101113, 0xe6002b},
    Scheme{"cadillac", 0x0c0d0f, 0xf4f6f8},
};
constexpr Scheme kDefaultScheme{"", 0x111318, 0xf4f6f8};
constexpr uint32_t kDefaultPaint = 0xe10600;
constexpr uint32_t kHelmets[] = {0xf2f4f6, 0xffd21f, 0x16a3ff, 0xff5a1f, 0x35d07f, 0xe0218a, 0x1b1d22, 0xb9f227};

/** "RB" was the whole name of a team in 2024, so it cannot be searched for inside other names. */
bool isRb(std::string_view team) {
  constexpr std::string_view kSponsor = "visa cash app ";
  if (team.starts_with(kSponsor)) team.remove_prefix(kSponsor.size());
  return team.starts_with("rb") && (team.size() == 2 || !std::isalnum(static_cast<unsigned char>(team[2])));
}

const Scheme& schemeOf(std::string_view team) {
  const auto it = std::find_if(kSchemes.begin(), kSchemes.end(), [&](const Scheme& s) { return team.find(s.team) != team.npos; });
  if (it != kSchemes.end()) return *it;
  return isRb(team) ? kSchemes[0] : kDefaultScheme;
}

}  // namespace

Livery liveryFor(const Driver& driver, size_t index) {
  std::string team = driver.team;
  std::transform(team.begin(), team.end(), team.begin(), [](unsigned char c) { return char(std::tolower(c)); });
  const Scheme& scheme = schemeOf(team);
  return {gfx::parseHexColor(driver.color, kDefaultPaint), scheme.trim, scheme.accent, kHelmets[index % std::size(kHelmets)]};
}

}  // namespace f1
