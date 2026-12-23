%% Script for generating Figure 7 using spherical simulator
%
% Author: Robin T. Bye
% Last updated: 25 April 2018

close all; clear variables; clc

%% Various settings

% Set directory for plots
plotdir = './plotsJNE/';
% Create directory if it does not exist
if (exist(plotdir,'dir') ~= 7), mkdir(plotdir), end

% Plot settings
axesdim = '3DC';
% axesdim = 'FPVC';
% axesdim = 'FPV2C';

perspective = '3D';

% Simulator settings
r0 = 5.0;
theta0 = pi/2;
phi0a = 0;
phi0b = pi/4;
ts = 0.05;
tf = 3.4;
caseB = 'B2';

% time interval between dots dk in multiples of 0.05 sec
dk = 20; % 1000 ms


%% Figure 7a and 7b

% Run simulation
gtgdata7a = simspherical(r0,theta0,phi0a,ts,tf*r0,caseB);
gtgdata7b = simspherical(r0,theta0,phi0b,ts,tf*r0,caseB);

% Fig 7a
fig7a = plotsingle(gtgdata7a,caseB,axesdim,perspective,r0,dk);

% Fig 7b
fig7b = plotsingle(gtgdata7b,caseB,axesdim,perspective,r0,dk);

%% Composed figure

% Prepare subplots
fig7 = figure;
h(1)=subplot(1,2,1);
h(2)=subplot(1,2,2);

% Paste figures onto the subplots
copyobj(allchild(get(fig7a,'CurrentAxes')),h(1));
copyobj(allchild(get(fig7b,'CurrentAxes')),h(2));


switch axesdim
    case '3DC'
        % Adjust scale for Fig 7a
        subplot(1,2,1)
        xticks((-10:2:10))
        yticks((-10:2:6))
        zticks((-8:2:10))
        axis([-10 10 -10 6 -10 10])
        pbaspect([18 16 20])
        
        % Adjust scale for Fig 7b
        subplot(1,2,2)
        xticks((-10:2:10))
        yticks((-10:2:6))
        zticks((-8:2:10))
        axis([-10 10 -10 6 -10 10])
        pbaspect([18 16 20])
        
    case 'FPVC'
        % Adjust scale for Fig 7a
        subplot(1,2,1)
        xticks((-8:2:8))
        yticks((0:2:6))
        zticks((0:2:10))
        axis([-8 8 0 6 0 10])
        pbaspect([16 6 10])
        
        % Adjust scale for Fig 7b
        subplot(1,2,2)
        xticks((-8:2:8))
        yticks((0:2:6))
        zticks((0:2:10))
        axis([-8 8 0 6 0 10])
        pbaspect([16 6 10])
        
    case 'FPV2C'
        % Adjust scale for Fig 7a
        subplot(1,2,1)
        xticks((-8:2:8))
        yticks((0:2:6))
        zticks((-6:2:10))
        axis([-8 8 0 6 -6 10])
        pbaspect([16 6 16])
        
        % Adjust scale for Fig 7b
        subplot(1,2,2)
        xticks((-8:2:8))
        yticks((0:2:6))
        zticks((-6:2:10))
        axis([-8 8 0 6 -6 10])
        pbaspect([16 6 16])
        
        
end

% Add minor grid, titles and labels for axes

subplot(1,2,1)
grid minor
title('(a)')
xlabel('$x$ (m)','Interpreter','latex')
ylabel('$y$ (m)','Interpreter','latex')
zlabel('$z$ (m)','Interpreter','latex')

subplot(1,2,2)
grid minor
title('(b)')
xlabel('$x$ (m)','Interpreter','latex')
ylabel('$y$ (m)','Interpreter','latex')
zlabel('$z$ (m)','Interpreter','latex')


%% Save figures

fig7a.PaperUnits = 'centimeters';
fig7a.PaperPosition = [0 0 20 20];
fig7b.PaperUnits = 'centimeters';
fig7b.PaperPosition = [0 0 20 20];
fig7.PaperUnits = 'centimeters';
fig7.PaperPosition = [0 0 20 20];

% Print pdf
print(fig7a,[plotdir 'Fig7a_' axesdim],'-dpdf','-r300')
print(fig7b,[plotdir 'Fig7b_' axesdim],'-dpdf','-r300')
print(fig7,[plotdir 'Fig7_' axesdim],'-dpdf','-r300')

% Print png
% print(fig7a,[plotdir 'Fig7a_' axesdim],'-dpng','-r600')
% print(fig7b,[plotdir 'Fig7b_' axesdim],'-dpng','-r600')
% print(fig7,[plotdir 'Fig7_' axesdim],'-dpng','-r600')

