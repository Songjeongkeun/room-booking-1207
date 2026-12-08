// 참고용 화면 테스트 (npm install 후 `npm test`). AC-001-01, AC-001-02
import React from "react";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, waitFor, cleanup } from "@testing-library/react";
import App from "./App.jsx";

const rooms = [
  { id: 1, name: "회의실 A", capacity: 4 },
  { id: 2, name: "회의실 B", capacity: 8 },
];

function mockFetch(postResponse) {
  global.fetch = vi.fn((url) => {
    if (url === "/api/rooms") {
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(rooms) });
    }
    return Promise.resolve(postResponse);
  });
}

async function fillForm() {
  await screen.findAllByText(/회의실 A/);
  fireEvent.change(screen.getByLabelText("회의실 선택"), { target: { value: "1" } });
  fireEvent.change(screen.getByLabelText("날짜"), { target: { value: "2099-01-01" } });
  fireEvent.change(screen.getByLabelText("시작 시각"), { target: { value: "10:00" } });
  fireEvent.change(screen.getByLabelText("끝 시각"), { target: { value: "11:00" } });
}

describe("SCR-001", () => {
  beforeEach(() =>
    mockFetch({
      ok: true,
      status: 201,
      json: () => Promise.resolve({ id: 1, room_id: 1, date: "2099-01-01", start_time: "10:00", end_time: "11:00" }),
    })
  );
  afterEach(cleanup);

  it("AC-001-02 버튼은 네 항목이 모두 선택되기 전에는 비활성", async () => {
    render(<App />);
    await screen.findAllByText(/회의실 A/);
    expect(screen.getByRole("button", { name: "예약하기" }).disabled).toBe(true);
    await fillForm();
    expect(screen.getByRole("button", { name: "예약하기" }).disabled).toBe(false);
  });

  it("AC-001-01 예약 성공 시 결과 표시", async () => {
    render(<App />);
    await fillForm();
    fireEvent.click(screen.getByRole("button", { name: "예약하기" }));
    await waitFor(() => expect(screen.getByTestId("reservation-result")).toBeTruthy());
  });

  it("AC-001-01 충돌(409) 시 안내 문구 표시", async () => {
    mockFetch({ ok: false, status: 409, json: () => Promise.resolve({ detail: "x" }) });
    render(<App />);
    await fillForm();
    fireEvent.click(screen.getByRole("button", { name: "예약하기" }));
    await screen.findByText("이미 같은 회의실의 같은 시간대에 예약이 있어 예약되지 않았습니다.");
  });
});
