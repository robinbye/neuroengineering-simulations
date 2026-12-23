%% Script for generating GTG geodesic coordinate grid
%
% Author: Robin T. Bye
%
% HMS 2019
% 
% Revision date: 27 September 2019

close all
clear all
clc

h1.fig = figure
Nfig = 4;
h1.ax = gobjects(Nfig);
for ii = 1:Nfig
    h1.ax(ii) = subplot(2,2,ii);
end

gtggrid_theta1;
gtggrid_theta2;

%% Figure 1 properties
h1.fig
h1.ax(1) = subplot(2,2,1)
% axis([-0.15,1.0,1.7,2.4])

% text(0.85,0.95,'$\theta_1 = 0.4152$',...
%     'Units','normalized',...
%     'Interpreter','latex')
% text(0.85,0.90,'$\theta_2 = 2.0757$',...
%     'Units','normalized',...
%     'Interpreter','latex')
grid
title('(a) $\theta_1$-$\theta_2$ plane','Interpreter','latex')
xlabel('$\theta_1$ (rad)','Interpreter','latex')
ylabel('$\theta_2$ (rad)','Interpreter','latex')
axis auto

h1.ax(2) = subplot(2,2,2)
% axis([-0.16,0.24,0.24,0.42])

% Moved to gtggrid_theta1
% x1 = l1*cos(theta1_init)
% y1 = l1*sin(theta1_init)
% x1extra = 1.5*l1*cos(theta1_init)
% y1extra = 1.5*l1*sin(theta1_init)
% x2 = x1 + l2*cos(theta1_init+theta2_init)
% y2 = y1 + l2*sin(theta1_init+theta2_init)
% linksx = [0; x1; x0];
% linksy = [0; y1; y0];
% linksxextra = [x1; x1extra];
% linksyextra = [y1; y1extra];

text(0.25,0.20,'$\theta_2 = 2.0757$','FontSize',12,'Interpreter','latex')
text(0.25,0.05,'$\theta_1 = 0.4152$','FontSize',12,'Interpreter','latex')
text(0,0.05,'shoulder',...
    'HorizontalAlignment','center','FontSize',12,'Interpreter','latex')
text(0.06,0.15,'hand','FontSize',12,'Interpreter','latex')
quiver(0.05,0.15,x0-0.05,y0-0.15,'k',...
    'LineWidth',1,...
    'AutoScaleFactor',0.9)

% Moved to gtggrid_theta1
% plot(linksx,linksy,'-k','LineWidth',2)
% plot(linksxextra,linksyextra,'--k','LineWidth',1)
% plot(0,0,'d',...
%     'MarkerEdgeColor','g',...
%     'MarkerFaceColor','g',...
%     'MarkerSize',4)

grid
title('(b) $x$-$y$ plane','Interpreter','latex')
xlabel('$x$ (m)','Interpreter','latex')
ylabel('$y$ (m)','Interpreter','latex')
axis auto

h1.ax(3) = subplot(2,2,3)
% axis([-0.16,0.24,0.24,0.42])
linksz = [-0.18; -0.18; -0.18];
plot3(linksx+0.21,linksy,linksz,'-k','LineWidth',2)
% plot3(0.21,0,-0.18,'d',...
%     'MarkerEdgeColor','g',...
%     'MarkerFaceColor','g',...
%     'MarkerSize',4)

grid
title('3D $x$-$y$ plane w/shifted origin','Interpreter','latex')
xlabel('$x$ (m)','Interpreter','latex')
ylabel('$y$ (m)','Interpreter','latex')
zlabel('$z$ (m)','Interpreter','latex')
axis auto

h1.ax(4) = subplot(2,2,4)
% axis([-0.16,0.24,0.24,0.42])

htheta = 0.5;
hphi = -0.4;
hrb = -1.2;
quiver3(htheta,hphi,hrb,...
    thetaG0-htheta,phiG0-hphi,rbar0ln-hrb,'k',...
    'LineWidth',1,...
    'AutoScaleFactor',1)
grid
title('(c) perceived space','Interpreter','latex')
xlabel('$\theta$ (rad)','Interpreter','latex')
ylabel('$\phi$ (rad)','Interpreter','latex')
zlabel('ln $r$ (m)','Interpreter','latex')
axis auto

% Change line of sight to cycoplean eye at egocentre as origin
% az = atan(0.33/0.21)*180/pi
% el = atan(0.18/0.33)*180/pi
% view(0,el)
% view(2,el) % Add a small angle to get 3D effect
% grid on

%% Copy figure and limit axes to area where all grid lines overlap
h2.fig = copyobj(h1.fig,0);

%% Figure 2 properties (zoom)
% Should match Fig. 6c and 6d in HMS2015
h2.ax(1) = subplot(2,2,1)
axis([-0.15,1.0,1.7,2.4])
% xticks = [0, 0.2, 0.4, 0.6, 0.8, 1]
% xticklabels({'0','0.2','0.4','0.6','0.8','1'})
title('$\theta_1$-$\theta_2$ plane','Interpreter','latex')
xlabel('$\theta_1$ (rad)','Interpreter','latex')
ylabel('$\theta_2$ (rad)','Interpreter','latex')
grid minor

h2.ax(2) = subplot(2,2,2)
axis([-0.16,0.24,0.24,0.42])
title('$x$-$y$ plane','Interpreter','latex')
xlabel('$x$ (m)','Interpreter','latex')
ylabel('$y$ (m)','Interpreter','latex')
grid minor

h2.ax(3) = subplot(2,2,3)
% axis([0,0.4,0.0,0.4,-0.3,0.0])
axis([-0.4,0.4,0.0,0.4,-0.3,0.0])
grid on
title('3D plane','Interpreter','latex')
xlabel('$x$ (m)','Interpreter','latex')
ylabel('$y$ (m)','Interpreter','latex')
zlabel('$z$ (m)','Interpreter','latex')

% az = atan(0.33/0.21)*180/pi
el = atan(0.18/0.33)*180/pi
% view(0,el)
view(2,el) % Add a small angle to get 3D effect
grid minor

h2.ax(4) = subplot(2,2,4)
% axis([0,0.4,0.0,0.4,-0.3,0.0])
axis([0.3,2.4,-1.2,-0.3,-1.6,-0.3])
grid minor
title('Perceived space','Interpreter','latex')
xlabel('$\theta$ (rad)','Interpreter','latex')
ylabel('$\phi$ (rad)','Interpreter','latex')
zlabel('ln $r$ (m)','Interpreter','latex')

%% Vertical figure 4a,b,c
h3.fig = figure;
h3.ax = gobjects(2);
for ii = 1:3
    h3.ax(ii) = subplot(3,1,ii);
end
h3.ax = h3.ax'
h3.ax2 = gobjects(size(h3.ax));
h3.ax2(1,1) = copyobj(h1.ax(1), h3.fig);
h3.ax2(2,1) = copyobj(h1.ax(4), h3.fig);
h3.ax2(3,1) = copyobj(h1.ax(2), h3.fig);
for ii = 1:3
    h3.ax2(ii).Position = h3.ax(ii).Position;
end
delete(h3.ax);

% h3.fig = figure
% h3.ax = gobjects(3);
% for ii = 1:3
%     h3.ax(ii) = subplot(3,1,ii);
% end
% pause
% h3.ax = copyobj([h2,h2,h1],[ax(1),ax(2),ax(4)])
 
%% Save Figure 1
filename = './figs/gtg2x2';
filename_eps2 = './figs/gtg2x2_eps2';

% print(h1.fig, '-dpdf', '-r600', filename)
% print(h1.fig, '-djpeg100', '-r600', filename)
% print(f1, '-deps', '-r600', filename)
% print(f1, '-deps2', '-r600', filename_eps2)
% print(h1.fig, '-dsvg', '-r600', filename)

%% Save Figure 2
filename2 = './figs/gtg2x2_zoom';
filename2_eps2 = './figs/gtg2x2_zoom_eps2';
% print(h2.fig, '-dpdf', '-r600', filename2)
% print(h2.fig, '-djpeg100', '-r600', filename2)
% print(f2, '-deps', '-r600', filename2)
% print(f2, '-deps2', '-r600', filename2_eps2)
% print(h2.fig, '-dsvg', '-r600', filename2)

%% Save Figure 3
filename3 = './figs/fig4_3';
print(h3.fig, '-dpdf', '-r600', '-fillpage',filename3)
print(h3.fig, '-djpeg100', '-r600', filename3)
