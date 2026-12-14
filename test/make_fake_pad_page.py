#!/usr/bin/env python3
"""Inject a fake DInput-style gamepad into index.html and write a test page.

The fake pad mimics the layout of a real DInput controller (Vader 5S Pro):
15 buttons, 11 axes, d-pad encoded as ONE axis with 8 discrete values,
triggers on separate axes resting at -1. No standard mapping.

Usage:  python3 test/make_fake_pad_page.py
Output: test/_test_calib.html
"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'index.html')
DST = os.path.join(HERE, '_test_calib.html')

HARNESS = r"""
/* ==== TEST HARNESS (仅测试页) ==== */
/* 按真机 Vader 5S Pro 的实测数据造：15 键 / 11 轴
   hat 全部编在轴 9 上（中心 -1.2857，八个方向各一档），LT=轴8，RT=轴10，静止 -1 */
var NEU=[0.0039,0.0039,0.0039,0,0,0.0039,0,0,-1,-1.2857,-1];
var fake={ id:'Vader 5S Pro (Vendor: 37d7 Product: 2816)',
  index:0, connected:true, mapping:'', timestamp:0,
  axes:NEU.slice(), buttons:[] };
for(var _i=0;_i<15;_i++) fake.buttons.push({pressed:false,value:0});
navigator.getGamepads=function(){ return [fake]; };
function neutral(){ fake.axes=NEU.slice(); for(var i=0;i<15;i++) fake.buttons[i]={pressed:false,value:0}; }
function setAx(i,v){ fake.axes[i]=v; }
function setBtn(i,on){ fake.buttons[i]={pressed:!!on,value:on?1:0}; }

var PLAN={
  0:function(){ setBtn(0,1); },        /* A */
  1:function(){ setBtn(1,1); },        /* B */
  2:function(){ setBtn(3,1); },        /* X */
  3:function(){ setBtn(4,1); },        /* Y */
  4:function(){ setBtn(6,1); },        /* LB */
  5:function(){ setBtn(7,1); },        /* RB */
  6:function(){ setAx(8,1); },         /* LT */
  7:function(){ setAx(10,1); },        /* RT */
  8:function(){ setBtn(10,1); },       /* View */
  9:function(){ setBtn(11,1); },       /* Menu */
  10:function(){ setAx(9,-1.0); },     /* ↑ */
  11:function(){ setAx(9,0.143); },    /* ↓ */
  12:function(){ setAx(9,0.714); },    /* ← */
  13:function(){ setAx(9,-0.429); },   /* → */
  14:function(){ setAx(0,1); },         /* 左摇杆最右 */
  15:function(){ setAx(1,-1); },        /* 左摇杆最上 */
  16:function(){ setAx(2,1); },         /* 右摇杆最右 */
  17:function(){ setAx(4,-1); },        /* 右摇杆最上（真机在轴4，不在轴3） */
  18:neutral
};

var last=-1, phase=0, tp=0, log=[], started=false;
setTimeout(function(){ document.getElementById('btnCalib').click(); started=true; }, 400);

function drive(){
  requestAnimationFrame(drive);
  if(!started || !calib) return;
  var i=calib.i, now=performance.now();
  if(i!==last){ last=i; neutral(); phase=0; tp=now; return; }
  if(phase===0 && now-tp>140){
    phase=1; tp=now; log.push('step'+i);
    if(PLAN[i]) PLAN[i]();
  }else if(phase===1 && now-tp>340){
    phase=2; neutral();
  }
}
requestAnimationFrame(drive);

window.__dbg=function(){
  return JSON.stringify({i:calib?calib.i:-1, rest:calib?calib.rest:null,
    det:document.getElementById('calibDet').textContent,
    step:document.getElementById('calibStep').textContent, log:log});
};

setTimeout(function(){
  var key='';
  for(var k in localStorage){ if(k.indexOf('padmap:')===0) key=k; }
  var out={ map:key?JSON.parse(localStorage.getItem(key)):null,
            warn:document.getElementById('calibWarn').textContent,
            step:document.getElementById('calibStep').textContent,
            hint:document.getElementById('stageHint').textContent };
  document.body.setAttribute('data-result', JSON.stringify(out));
  console.log('RESULT'+JSON.stringify(out));
}, 20000);

/* 标定后验证渲染：逐个给输入，读 SVG 状态 */
setTimeout(function(){
  var seq=[
    ['neutral', function(){ neutral(); }],
    ['up',      function(){ neutral(); setAx(9,-1.0); }],
    ['down',    function(){ neutral(); setAx(9,0.143); }],
    ['left',    function(){ neutral(); setAx(9,0.714); }],
    ['right',   function(){ neutral(); setAx(9,-0.429); }],
    ['upLeft',  function(){ neutral(); setAx(9,1.0); }],
    ['LTfull',  function(){ neutral(); setAx(8,1); }],
    ['RTfull',  function(){ neutral(); setAx(10,1); }],
    ['LsRight', function(){ neutral(); setAx(0,1); }],
    ['LsUp',    function(){ neutral(); setAx(1,-1); }],
    ['RsRight', function(){ neutral(); setAx(2,1); }],
    ['RsUp',    function(){ neutral(); setAx(4,-1); }],
    ['RsDown',  function(){ neutral(); setAx(4,1); }],
    ['RTnone',  function(){ neutral(); }]
  ];
  var idx=0, rows=[];
  function step(){
    if(idx>=seq.length){
      document.body.setAttribute('data-verify', JSON.stringify(rows));
      return;
    }
    var it=seq[idx++]; it[1]();
    setTimeout(function(){
      rows.push(it[0]+' L='+document.getElementById('kvL').textContent
        +' R='+document.getElementById('kvR').textContent
        +' up='+document.getElementById('dUpBg').getAttribute('fill-opacity')
        +' dn='+document.getElementById('dDnBg').getAttribute('fill-opacity')
        +' lf='+document.getElementById('dLtBg').getAttribute('fill-opacity')
        +' rt='+document.getElementById('dRtBg').getAttribute('fill-opacity')
        +' LT='+document.getElementById('kvLT').textContent
        +' RT='+document.getElementById('kvRT').textContent);
      step();
    },260);
  }
  step();
},20600);
/* ==== /TEST HARNESS ==== */
"""

s = open(SRC, encoding='utf-8').read()
tail = '\nrequestAnimationFrame(tick);\n})();'
assert tail in s, 'tail anchor missing'
s = s.replace(tail, '\n' + HARNESS + tail, 1)
open(DST, 'w', encoding='utf-8').write(s)
print('ok', DST, len(s))
