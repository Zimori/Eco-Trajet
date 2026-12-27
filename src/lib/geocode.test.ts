import { searchPlaces } from "./geocode";

const search = jest.fn();
jest.mock("leaflet-geosearch", () => ({
  OpenStreetMapProvider: jest.fn().mockImplementation(() => ({ search })),
}));

const place = (label: string, x = 2) => ({ label, x, y: 48, raw: {} });

beforeEach(() => {
  jest.useFakeTimers();
  jest.advanceTimersByTime(10_000); // let the gap after the previous test's request pass
  search.mockReset();
  search.mockResolvedValue([place("A")]);
});

afterEach(() => jest.useRealTimers());

it("keeps the first place of each label, then at most five", async () => {
  search.mockResolvedValue([place("A", 1), place("A", 9), ...["B", "C", "D", "E", "F"].map((l) => place(l))]);
  const pending = searchPlaces("dedupe");
  await jest.runAllTimersAsync();
  const results = await pending;
  expect(results.map((r) => r.label)).toEqual(["A", "B", "C", "D", "E"]);
  expect(results[0]).toEqual({ label: "A", x: 1, y: 48 });
});

it("asks once for the same text, even while the first answer is pending", async () => {
  const both = Promise.all([searchPlaces("Paris"), searchPlaces(" paris ")]);
  await jest.runAllTimersAsync();
  await both;
  await searchPlaces("PARIS");
  expect(search).toHaveBeenCalledTimes(1);
});

it("leaves more than a second between two requests", async () => {
  const times: number[] = [];
  search.mockImplementation(async () => {
    times.push(Date.now());
    return [];
  });
  const all = Promise.all([searchPlaces("one"), searchPlaces("two"), searchPlaces("three")]);
  await jest.runAllTimersAsync();
  await all;
  expect(times).toHaveLength(3);
  expect(times[1] - times[0]).toBeGreaterThan(1000);
  expect(times[2] - times[1]).toBeGreaterThan(1000);
});

it("does not cache a failure", async () => {
  search.mockRejectedValueOnce(new Error("offline"));
  const failed = expect(searchPlaces("retry")).rejects.toThrow("offline");
  await jest.runAllTimersAsync();
  await failed;
  const retried = searchPlaces("retry");
  await jest.runAllTimersAsync();
  expect(await retried).toHaveLength(1);
});
