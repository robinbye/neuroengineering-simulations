% Script to save Simulink diagram and figures

print -sgtg_hms -dpdf -r600 gtg_hms
print -sgtg_hms -deps2 -r600 gtg_hms
print -sgtg_hms -djpeg100 -r600 gtg_hms

%%
print -sgtg_hms -dsvg -r600 gtg_hms


%% Tiff becomes really big
print -sgtg_hms -dtiff -r300 gtg_hms