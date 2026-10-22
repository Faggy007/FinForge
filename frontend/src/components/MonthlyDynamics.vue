<template>
  <div class="monthly-dynamics-card" id="analytics">
    <div class="header">
      <div>
        <h3 class="title font-heading">
          Динамика: Поступления и расходы
        </h3>
        <div class="text-[10px] text-[#5F5F66]">Аналитический срез за 6 месяцев</div>
      </div>
      <div class="flex items-center gap-3 text-xs text-[#5F5F66]">
        <span class="flex items-center gap-1.5"><i class="w-2.5 h-2.5 rounded bg-[#17D055] inline-block"></i> Поступления</span>
        <span class="flex items-center gap-1.5"><i class="w-2.5 h-2.5 rounded bg-[#EF3124] inline-block"></i> Расходы</span>
      </div>
    </div>

    <div class="bar-chart">
      <div class="y-lines"><i></i><i></i><i></i><i></i></div>
      <div class="bar-group"><div><i style="height:61%"></i><b style="height:48%"></b></div><span>Май</span></div>
      <div class="bar-group"><div><i style="height:74%"></i><b style="height:57%"></b></div><span>Июн</span></div>
      <div class="bar-group"><div><i style="height:66%"></i><b style="height:72%"></b></div><span>Июл</span></div>
      <div class="bar-group"><div><i style="height:84%"></i><b style="height:64%"></b></div><span>Авг</span></div>
      <div class="bar-group"><div><i style="height:69%"></i><b style="height:76%"></b></div><span>Сен</span></div>
      <div class="bar-group active"><div><i style="height:90%"></i><b style="height:71%"></b></div><span>Окт</span></div>
    </div>

    <div class="mt-3 pt-3 border-t border-[#E7E8EB] flex justify-between text-xs">
      <div>
        <span class="text-[#5F5F66]">Средний приток:</span>
        <strong class="font-num text-[#121213] ml-1">3,8 млн ₽</strong>
      </div>
      <div>
        <span class="text-[#5F5F66]">Чистый поток:</span>
        <strong class="font-num text-[#17D055] ml-1">+420 000 ₽</strong>
      </div>
    </div>
  </div>
</template>

<style lang="scss" src="@/styles/MonthlyDynamics.scss"></style>
