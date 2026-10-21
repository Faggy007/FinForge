<template>
  <div class="alfa-card p-4" id="applications">
    <div class="flex items-center justify-between pb-2 border-b border-[#E4E6EA]">
      <div>
        <h3 class="text-xs font-black text-[#0B1F35] uppercase tracking-wide font-heading">
          Активная заявка
        </h3>
        <div class="text-[10px] text-[#505759]">Инвестиционный кредит</div>
      </div>
      <span class="text-[10px] font-bold text-amber-700 bg-amber-50 border border-amber-200 px-1.5 py-0.5 rounded">
        На рассмотрении
      </span>
    </div>

    <div class="mt-2.5 flex items-baseline justify-between font-num">
      <strong class="text-lg font-black text-[#0B1F35]">2 800 000 ₽</strong>
      <span class="text-xs text-[#505759]">на 36 месяцев</span>
    </div>

    <div class="steps mt-3">
      <div class="done"><i>✓</i><span>Заявка</span></div>
      <b></b>
      <div class="done"><i>✓</i><span>Проверка</span></div>
      <b></b>
      <div class="current"><i>3</i><span>Решение</span></div>
      <b></b>
      <div><i>4</i><span>Выдача</span></div>
    </div>

    <div class="p-2 bg-[#F8F9FA] rounded text-[11px] text-[#505759] flex items-center gap-2 mt-3">
      <span class="text-base">⏳</span>
      <div>
        <strong class="text-[#0B1F35] block">Решение ожидается сегодня</strong>
        <span>Дополнительных документов не требуется</span>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/ActiveApplication.scss"></style>
