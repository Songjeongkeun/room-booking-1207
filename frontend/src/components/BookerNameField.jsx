import React, { useState } from "react";

export const NAME_REQUIRED_MESSAGE = "이름을 입력해 주세요";

// 앞뒤 공백을 제거(trim)한 결과가 비어 있지 않아야 유효한 이름이다.
export function isBookerNameValid(value) {
  return (value || "").trim().length > 0;
}

// SCR-004 예약자 이름 입력란.
// 이름이 trim 후 비어 있으면(공백만 입력 포함) 안내를 표시하고, 부모의 '예약하기' 버튼은 비활성화된다.
// TODO(결정 필요): 안내 표시 시점 — 입력란을 한 번 건드린 뒤에만 표시(처음 진입 시에는 버튼만 비활성).
export default function BookerNameField({ value, onChange }) {
  const [touched, setTouched] = useState(false);
  const showHint = touched && !isBookerNameValid(value);

  return (
    <div className="booker-name-field">
      <label>
        예약자 이름
        <input
          type="text"
          value={value}
          aria-invalid={showHint}
          onChange={(e) => {
            setTouched(true);
            onChange(e.target.value);
          }}
          onBlur={() => setTouched(true)}
        />
      </label>
      {showHint && (
        <p className="message error name-hint" role="alert" data-testid="booker-name-hint">
          {NAME_REQUIRED_MESSAGE}
        </p>
      )}
    </div>
  );
}
