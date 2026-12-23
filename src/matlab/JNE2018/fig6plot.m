%% Script for generating Figure 6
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
% axesdim = 'FPV';
% axesdim = 'FPV2';

perspective = '3D';

% Simulator settings
r0 = 5.0;
theta0 = pi/2;
phi0a = 0;
phi0b = pi/4;
ts = 0.05;
tf = 3.4;
caseB = 'B2';

% Time interval between dots dk in multiples of 0.05 sec
dk = 10; % 50 ms x dk 

% Length of egocentre arrows
arrowL = 2;

%% Run simulations
gtgdata6a = simspherical(r0,theta0,phi0a,ts,tf*r0,caseB);
gtgdata6b = simspherical(r0,theta0,phi0b,ts,tf*r0,caseB);

%% Fig. 6a
fig6a = plotsingle(gtgdata6a,caseB,axesdim,perspective,r0,dk);
title('(a)','Interpreter','latex')

% Arrow towards alpha from egocentre
scatter3(0,0,0, ...
        'MarkerEdgeColor','k', ...
        'MarkerFaceColor','k')
arrow([0,0,0],[0,arrowL*cos(phi0a),arrowL*sin(phi0a)],...
    'Width',2,'Length',20,'Page',1,'CrossDir',[1,0,0])

% Save fig file
saveas(gcf,'fig6a','fig')

%% Fig. 6b
fig6b = plotsingle(gtgdata6b,caseB,axesdim,perspective,r0,dk);
title('(b)','Interpreter','latex')

% Arrow towards alpha from egocentre
scatter3(0,0,0, ...
        'MarkerEdgeColor','k', ...
        'MarkerFaceColor','k')
arrow([0,0,0],[0,arrowL*cos(phi0b),arrowL*sin(phi0b)],...
    'Width',2,'Length',20,'Page',1,'CrossDir',[1,0,0])

% Save fig file
saveas(gcf,'fig6b','fig')

%% Figure 6 (composed of 6a and 6b)

% Prepare subplots
fig6 = figure;
h(1)=subplot(1,2,1);
h(2)=subplot(1,2,2);

% Paste figures onto the subplots
copyobj(allchild(get(fig6a,'CurrentAxes')),h(1));
copyobj(allchild(get(fig6b,'CurrentAxes')),h(2));

% 3D or FPV views
switch axesdim
    case '3D'
        % Adjust scale for Fig 6a
        subplot(1,2,1)
        sq = r0;
        xticks((-sq:sq))
        yticks((-sq:sq))
        zticks((-sq:sq))
        axis([-sq sq -sq sq -sq sq])
        pbaspect([1 1 1])
        
        % Adjust scale for Fig 6b
        subplot(1,2,2)
        sq = r0;
        xticks((-sq:sq))
        yticks((-sq:sq))
        zticks((-sq:sq))
        axis([-sq sq -sq sq -sq sq])
        pbaspect([1 1 1])
        
    case 'FPV'
        % Adjust scale for Fig 6a
        subplot(1,2,1)
        sq = r0;
        xticks((-sq:sq))
        yticks((0:sq))
        zticks((0:sq))
        axis([-sq sq 0 sq 0 sq])
        pbaspect([2 1 1])
        
        % Adjust scale for Fig 6b
        subplot(1,2,2)
        sq = r0;
        xticks((-sq:sq))
        yticks((0:sq))
        zticks((0:sq))
        axis([-sq sq 0 sq 0 sq])
        pbaspect([2 1 1])
        
    case 'FPV2'
        % Adjust scale for Fig 6a
        subplot(1,2,1)
        sq = r0;
        xticks((-sq:sq))
        yticks((0:sq))
        zticks((-sq:sq))
        axis([-sq sq 0 sq -sq sq])
        pbaspect([2 1 2])
        
        % Adjust scale for Fig 6b
        subplot(1,2,2)
        sq = r0;
        xticks((-sq:sq))
        yticks((0:sq))
        zticks((-sq:sq))
        axis([-sq sq 0 sq -sq sq])
        pbaspect([2 1 2])

        
end

%% Add minor grid, titles and labels for axes

% Fig. 6a
subplot(1,2,1)
grid minor
title('(a)','Interpreter','latex')
xlabel('$x$ (m)','Interpreter','latex')
ylabel('$y$ (m)','Interpreter','latex')
zlabel('$z$ (m)','Interpreter','latex')

% Fig. 6b
subplot(1,2,2)
grid minor
title('(b)','Interpreter','latex')
xlabel('$x$ (m)','Interpreter','latex')
ylabel('$y$ (m)','Interpreter','latex')
zlabel('$z$ (m)','Interpreter','latex')


%% Paper units and position
fig6a.PaperUnits = 'centimeters';
fig6a.PaperPosition = [0 0 20 20];
fig6b.PaperUnits = 'centimeters';
fig6b.PaperPosition = [0 0 20 20];
fig6.PaperUnits = 'centimeters';
fig6.PaperPosition = [0 0 20 20];

% Print pdf
% print(fig6a,[plotdir 'Fig6a_' axesdim],'-dpdf','-r300')
% print(fig6b,[plotdir 'Fig6b_' axesdim],'-dpdf','-r300')
% print(fig6,[plotdir 'Fig6_' axesdim],'-dpdf','-r300')

% Print png
print(fig6a,[plotdir 'Fig6a_' axesdim],'-dpng','-r600')
print(fig6b,[plotdir 'Fig6b_' axesdim],'-dpng','-r600')
print(fig6,[plotdir 'Fig6_' axesdim],'-dpng','-r600')

%% Save Plotly interactive html 
% fig2plotly(fig6a,'filename','Fig6a','offline',true)
% fig2plotly(fig6b,'filename','Fig6b','offline',true)

