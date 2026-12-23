%% Script for generating Figure 7 using cartesian simulator
%
% Author: Robin T. Bye
% Last updated: 3 May 2018

close all; clear variables; clc

%% Figure 7b vs 6b
% looking along axis from north pole to origin
fig6b = open('fig6b.fig')
view(180,45)
% pbaspect([1,1,1])
print(fig6b,'Fig6b_np_origin','-dpng','-r600')

fig7b = open('fig7b_3DC.fig')
view(180,45)
print(fig7b,'Fig7b_np_origin','-dpng','-r600')
% pbaspect([1,1,1])
% print(fig7b,'Fig7b_np_origin_eqax','-dpng','-r600')


%% Figure 7b vs 5d
% camera at same height as alpha(0) looking horizontally along negative y-axis
ax=gca;
ax.CameraPosition = [0,10,5*sin(pi/4)]
ax.CameraTarget   = [0,0,5*sin(pi/4)]
view(180,0)
print(fig7b,'Fig7b_np_horz','-dpng','-r600')
pbaspect([1,1,1])
print(fig7b,'Fig7b_np_horz_eqax','-dpng','-r600')
pbaspect([sin(pi/4),1,1])
print(fig7b,'Fig7b_np_horz_x_sinPi4','-dpng','-r600')

%%


 

%%

fig7bP = fig2plotly(fig7b,'filename','fig7b','strip',false); 
