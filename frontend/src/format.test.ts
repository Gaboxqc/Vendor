import { describe, expect, it } from "vitest";
import { day, moment, nio, safeUrl, todayInManagua, usd } from "./format";

describe("format", () => {
  it("writes money with thousands and the right currency", () => {
    expect(usd("99.00")).toBe("$99.00");
    expect(usd("1234.50")).toBe("$1,234.50");
    expect(nio("6500.00")).toBe("C$6,500.00");
    expect(nio("1250000.00")).toBe("C$1,250,000.00");
  });

  it("writes dates in Spanish", () => {
    expect(day("2026-12-16")).toBe("16 dic 2026");
    expect(day("2027-01-03")).toBe("3 ene 2027");
  });

  it("shows UTC times in Managua time, UTC-6", () => {
    expect(moment("2026-12-17T14:05:00Z")).toBe("17 dic 2026, 8:05 a. m.");
    expect(moment("2026-12-17T18:00:00Z")).toBe("17 dic 2026, 12:00 p. m.");
    // Just after midnight UTC is still the day before in Managua.
    expect(moment("2026-12-17T03:30:00Z")).toBe("16 dic 2026, 9:30 p. m.");
    expect(moment("2026-12-17T06:00:00Z")).toBe("17 dic 2026, 12:00 a. m.");
  });

  it("keeps only https links", () => {
    expect(safeUrl("https://www.siman.com/ni")).toBe("https://www.siman.com/ni");
    expect(safeUrl("http://www.siman.com/ni")).toBeNull();
    expect(safeUrl("javascript:alert(1)")).toBeNull();
  });
});

describe("todayInManagua", () => {
  it("is still yesterday in Managua before 6 a.m. UTC", () => {
    expect(todayInManagua(new Date("2026-12-18T05:59:00Z"))).toBe("2026-12-17");
    expect(todayInManagua(new Date("2026-12-18T06:00:00Z"))).toBe("2026-12-18");
  });
});
