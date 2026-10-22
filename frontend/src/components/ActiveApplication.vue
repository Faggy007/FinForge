<template>
  <div class="active-application-card" id="applications">
    <div class="card-top">
      <div>
        <h3 class="card-title font-heading">
          Активная заявка
        </h3>
        <div class="text-[10px] text-[#5F5F66]">Инвестиционный кредит</div>
      </div>
      <span class="text-[10px] font-bold text-amber-700 bg-amber-50 border border-amber-200 px-1.5 py-0.5 rounded">
        На рассмотрении
      </span>
    </div>

    <div class="mt-2.5 flex items-baseline justify-between font-num">
      <strong class="text-lg font-black text-[#121213]">2 800 000 ₽</strong>
      <span class="text-xs text-[#5F5F66]">на 36 месяцев</span>
    </div>

    <div class="steps">
      <div class="done"><i>✓</i><span>Заявка</span></div>
      <b></b>
      <div class="done"><i>✓</i><span>Проверка</span></div>
      <b></b>
      <div class="current"><i>3</i><span>Решение</span></div>
      <b></b>
      <div><i>4</i><span>Выдача</span></div>
    </div>

    <div class="p-2.5 bg-[#F8F9FA] rounded-lg border border-[#E7E8EB] text-[11px] text-[#5F5F66] flex items-center gap-2.5 mt-3">
      <span class="text-base">⏳</span>
      <div>
        <strong class="text-[#121213] block">Решение ожидается сегодня</strong>
        <span>Дополнительных документов не требуется</span>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/ActiveApplication.scss"></style>
