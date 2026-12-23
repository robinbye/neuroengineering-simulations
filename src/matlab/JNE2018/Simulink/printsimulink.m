% Script to save Simulink diagram and figures

%% PDF
print -sgtgsimulink -dpdf -r600 gtgsimulink

%% JPEG
print -sgtgsimulink -djpeg100 -r600 gtgsimulink

%% PNG
print -sgtgsimulink -dpng -r600 gtgsimulink

%% SVG
print -sgtgsimulink -dsvg -r600 gtgsimulink