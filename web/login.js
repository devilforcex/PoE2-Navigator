"use strict";
(() => {
  const button = document.getElementById("steam");
  const status = document.getElementById("loginStatus");
  const outcome = new URLSearchParams(location.search).get("login");
  if (outcome) history.replaceState(null, "", "/");
  let signedIn = false, sequence = 0;
  async function refresh(logout = false) {
    const current = ++sequence;
    button.disabled = true;
    try {
      const response = await fetch("/api/auth?action=" + (logout ? "logout" : "session"),
        {method:logout ? "POST" : "GET",cache:"no-store"});
      if (!response.ok) throw Error();
      const {steamId} = await response.json();
      if (current !== sequence) return;
      signedIn = Boolean(steamId);
      button.textContent = signedIn ? "Изход от Steam профила" : "Вход със Steam ↗";
      status.textContent = signedIn
        ? "Steam ••••" + steamId.slice(-4) + (outcome === "success"
          ? " · Входът е успешен. Върни се в първия раздел." : " · Героите от PoE 2 не се зареждат автоматично.")
        : logout ? "Излезе от профила в Navigator."
        : outcome === "failed" ? "Steam не потвърди входа. Опитай отново."
        : outcome === "cancelled" ? "Входът е отменен."
        : "Входът потвърждава SteamID. Прогресът остава в този раздел.";
      button.disabled = false;
    } catch {
      if (current !== sequence) return;
      status.textContent = "Входът временно е недостъпен. Журналът работи без вход.";
    }
  }
  button.onclick = () => signedIn ? refresh(true)
    : window.open("/api/auth?action=steam", "_blank", "noopener,noreferrer");
  window.addEventListener("focus", () => refresh());
  refresh();
})();
