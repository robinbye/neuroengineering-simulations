% Script to save Simulink diagram and figures

%% PDF 
print -sgtg -dpdf -r600 gtg_old
print -sgtg_hms2015 -dpdf -r600 gtg__hms2015

%% EPS
print -sgtg -deps2 -r600 gtg_old
print -sgtg_hms2015 -deps2 -r600 gtg__hms2015

%% JPEG
print -sgtg -djpeg100 -r600 gtg_old
print -sgtg_hms2015 -djpeg100 -r600 gtg__hms2015

%% SVG
print -sgtg -dsvg -r600 gtg_hms
print -sgtg_hms2015 -dsvg -r600 gtg__hms2015


%% Tiff (becomes really big)
print -sgtg -dtiff -r300 gtg_hms
print -sgtg_hms2015 -dtiff -r300 gtg__hms2015
