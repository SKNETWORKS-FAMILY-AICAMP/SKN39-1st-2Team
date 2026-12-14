// Read the currently displayed public result page in Chrome.
// This helper has no network calls. Select and load each listing page separately.
function readDanawaPage() {
  const rows = [];
  for (const card of document.querySelectorAll('ul[aria-label="중고차 검색 결과"] > li')) {
    const fields = Array.from(card.children);
    if (fields.length !== 5) continue;
    const [car, year, mileage, price, dealer] = fields;
    const [thumbnail, listing] = car.querySelectorAll('a[href^="/usedcar/loading-bridge?"]');
    if (!thumbnail || !listing) continue;

    const attributes = Array.from(listing.parentElement.nextElementSibling?.children ?? [])
      .slice(0, 3)
      .map(element => element.textContent.trim());
    const location = Array.from(dealer.querySelectorAll("span"))
      .slice(0, 2)
      .map(element => element.textContent.trim());
    rows.push([
      listing.getAttribute("href"),
      thumbnail.querySelector("img")?.getAttribute("alt") ?? "",
      listing.textContent.trim(),
      attributes[0] ?? "",
      attributes[1] ?? "",
      attributes[2] ?? "",
      year.textContent.trim(),
      mileage.textContent.trim(),
      price.textContent.trim(),
      dealer.querySelector("img")?.getAttribute("alt") ?? "",
      location[0] ?? "",
      location[1] ?? "",
    ]);
  }
  return rows;
}

function danawaSnapshot(scope = "전체 검색 등록일순") {
  const url = new URL(document.URL);
  if (url.hostname !== "auto.danawa.com" || url.pathname !== "/usedcar/list") {
    throw new Error("다나와 자동차의 중고차 목록을 먼저 여세요.");
  }
  const page = Number(document.querySelector('a[aria-current="page"]')?.textContent ?? "1");
  url.searchParams.delete("Page");
  const rows = readDanawaPage();
  if (!rows.length) throw new Error("현재 페이지에서 공개 매물을 찾지 못했습니다.");
  return {
    source: url.href,
    method: "Chrome 브라우저 직접 수집",
    scope,
    collectedAt: new Date().toISOString(),
    pages: [[page, rows]],
  };
}
