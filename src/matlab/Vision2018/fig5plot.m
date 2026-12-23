%% Script for generating Figure 5
%
% Author: Robin T. Bye
% Last updated: 27 April 2018

close all; clear variables; clc

%% Various settings
 
% Set directory for plots
plotdir = './plotsJNE/';
% Create directory if it does not exist
if (exist(plotdir,'dir') ~= 7), mkdir(plotdir), end

% Plot settings
axesdim = '3D';
perspective = '3D';

% Simulator settings
r0AC = 1.0;
r0BD = 5.0;
theta0 = pi/2;
phi0 = 0;
ts = 0.05;
tf = 3.4;
caseB = 'B1';

% Time interval between dots dk in multiples of 0.05 sec
dk = 10; % 50 ms x dk 

%% Run simulations
gtgdata5AC = simspherical(r0AC,theta0,phi0,ts,tf*r0AC,caseB);
gtgdata5BD = simspherical(r0BD,theta0,phi0,ts,tf*r0BD,caseB);

%% Fig. 5a
fig5a = plotsingle(gtgdata5AC,caseB,'3D','XY',r0AC,dk);
title('(a)','Interpreter','latex')
saveas(gcf,'fig5a','fig')

%% Fig. 5b 
fig5b = plotsingle(gtgdata5BD,caseB,'3D','XY',r0BD,dk);
title('(b)','Interpreter','latex')
saveas(gcf,'fig5b','fig')

%% Fig. 5c
fig5c = plotsingle(gtgdata5AC,caseB,'3D-zoom','XY',r0AC,dk);
title('(c)','Interpreter','latex')
saveas(gcf,'fig5c','fig')

%% Fig. 5d 
fig5d = plotsingle(gtgdata5BD,caseB,'3D-zoom','XY',r0BD,dk);
title('(d)','Interpreter','latex')
saveas(gcf,'fig5d','fig')

%% Composed figure

% Prepare subplots
fig5 = figure;
h(1)=subplot(2,2,1);
h(2)=subplot(2,2,2);
h(3)=subplot(2,2,3);
h(4)=subplot(2,2,4);

% Paste figures onto the subplots
copyobj(allchild(get(fig5a,'CurrentAxes')),h(1));
copyobj(allchild(get(fig5b,'CurrentAxes')),h(2));
copyobj(allchild(get(fig5c,'CurrentAxes')),h(3));
copyobj(allchild(get(fig5d,'CurrentAxes')),h(4));

%% Adjustments for Fig 5a
subplot(2,2,1)
sq = 10;
xticks((-sq:2:sq))
yticks((-sq:2:sq))
zticks((-sq:2:sq))
axis([-sq sq -sq sq -sq sq])
pbaspect([1 1 1])
grid minor
az = 0;
el = 90;
view(az,el)
title('(a)','Interpreter','latex')
ylabel('$y$ (m)','Interpreter','latex')

%% Adjustments for Fig 5b
subplot(2,2,2)
sq = 10;
xticks((-sq:2:sq))
yticks((-sq:2:sq))
zticks((-sq:2:sq))
axis([-sq sq -sq sq -sq sq])
pbaspect([1 1 1])
grid minor
az = 0;
el = 90;
view(az,el)
title('(b)','Interpreter','latex')

%% Adjustments for Fig 5c
subplot(2,2,3)

% Plot initial velocities (arrows) for Fig. 5c
hold on
[X,Y,Z,VX0,VY0,VZ0] = gtgdata5AC{1:6};
quiver3(gca,X(1,:),Y(1,:),Z(1,:),VX0,VY0,VZ0, ...
    'Color','k', ...
    'AutoScale','off', ...
    'LineWidth',0.5);
quiver3(gca,X(1,1),Y(1,1),Z(1,1),VX0(1),VY0(1),VZ0(1), ...
    'Color','k', ...
    'AutoScale','off', ...
    'LineWidth',0.5);
quiver3(gca,X(1,19),Y(1,19),Z(1,19),VX0(19),VY0(19),VZ0(19), ...
    'Color','k', ...
    'AutoScale','off', ...
    'LineWidth',0.5);
sq = 2;
xticks((-sq:sq))
yticks((r0AC-sq:sq+r0AC))
zticks((-sq:sq))
axis([-sq sq r0AC-sq r0AC+sq -sq sq])
pbaspect([1 1 1])
grid minor
az = 0;
el = 90;
view(az,el)
title('(c)','Interpreter','latex')
xlabel('$x$ (m)','Interpreter','latex')
ylabel('$y$ (m)','Interpreter','latex')

%% Adjustments for Fig 5d
subplot(2,2,4)

% Plot initial velocities (arrows) for Fig. 5d
hold on
[X,Y,Z,VX0,VY0,VZ0] = gtgdata5BD{1:6};
quiver3(gca,X(1,:),Y(1,:),Z(1,:),VX0,VY0,VZ0, ...
    'Color','k', ...
    'AutoScale','off', ...
    'LineWidth',0.5);
quiver3(gca,X(1,1),Y(1,1),Z(1,1),VX0(1),VY0(1),VZ0(1), ...
    'Color','k', ...
    'AutoScale','off', ...
    'LineWidth',0.5);
quiver3(gca,X(1,19),Y(1,19),Z(1,19),VX0(19),VY0(19),VZ0(19), ...
    'Color','k', ...
    'AutoScale','off', ...
    'LineWidth',0.5);
sq = 2;
xticks((-sq:sq))
yticks((r0BD-sq:r0BD+sq))
zticks((-sq:sq))
axis([-sq sq r0BD-sq r0BD+sq -sq sq])
pbaspect([1 1 1])
grid minor
z = 0;
el = 90;
view(az,el)
title('(d)','Interpreter','latex')
xlabel('$x$ (m)','Interpreter','latex')

%% Paper units and position
fig5a.PaperUnits = 'centimeters';
fig5a.PaperPosition = [0 0 20 20];
fig5b.PaperUnits = 'centimeters';
fig5b.PaperPosition = [0 0 20 20];
fig5c.PaperUnits = 'centimeters';
fig5c.PaperPosition = [0 0 20 20];
fig5d.PaperUnits = 'centimeters';
fig5d.PaperPosition = [0 0 20 20];
fig5.PaperUnits = 'centimeters';
fig5.PaperPosition = [0 0 20 20];

%% Print pdf
% print(fig5a,[plotdir 'Fig5a'],'-dpdf','-r300')
% print(fig5b,[plotdir 'Fig5b'],'-dpdf','-r300')
% print(fig5c,[plotdir 'Fig5c'],'-dpdf','-r300')
% print(fig5d,[plotdir 'Fig5d'],'-dpdf','-r300')
% print(fig5,[plotdir 'Fig5'],'-dpdf','-r300')

%% Print png
print(fig5a,[plotdir 'Fig5a'],'-dpng','-r600')
print(fig5b,[plotdir 'Fig5b'],'-dpng','-r600')
print(fig5c,[plotdir 'Fig5c'],'-dpng','-r600')
print(fig5d,[plotdir 'Fig5d'],'-dpng','-r600')
print(fig5,[plotdir 'Fig5'],'-dpng','-r600')

%% Save Plotly interactive html 
% fig2plotly(fig5a,'filename','Fig5a','offline',true,'strip',false)
% fig2plotly(fig5b,'filename','Fig5b','offline',true,'strip',false)
% fig2plotly(fig5c,'filename','Fig5c','offline',true,'strip',false)
% fig2plotly(fig5d,'filename','Fig5d','offline',true,'strip',false)

