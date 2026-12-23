%% Script for generating GTG geodesic coordinate grid
%
% Author: Robin T. Bye
%
% HMS 2019
%
% Revision date: 8 August 2019

close all
clear all
clc
f1 = figure

gtggrid_horizontal;
gtggrid_vertical;
gtggrid_theta1;
gtggrid_theta2;

%% Figure 1 properties

figure(f1)

subplot(2,2,1)
% axis([-0.22,0.235,0.19,0.46])
grid
title('$x$-$y$ plane','Interpreter','latex')
xlabel('(a) $x$ (m)','Interpreter','latex')
ylabel('$y$ (m)','Interpreter','latex')
axis auto

subplot(2,2,2)
% axis([-0.18,1.22,1.5,2.58])
grid
title('$\theta_1$-$\theta_2$ plane','Interpreter','latex')
xlabel('(b) $\theta_1$ (rad)','Interpreter','latex')
ylabel('$\theta_2$ (rad)','Interpreter','latex')
axis auto

subplot(2,2,3)
% axis([-0.15,1.0,1.7,2.4])
grid
title('$\theta_1$-$\theta_2$ plane','Interpreter','latex')
xlabel('(c) $\theta_1$ (rad)','Interpreter','latex')
ylabel('$\theta_2$ (rad)','Interpreter','latex')
axis auto

subplot(2,2,4)
% axis([-0.16,0.24,0.24,0.42])
grid
title('$x$-$y$ plane','Interpreter','latex')
xlabel('(d) $x$ (m)','Interpreter','latex')
ylabel('$y$ (m)','Interpreter','latex')
axis auto

%% Copy figure and limit axes to area where all grid lines overlap
f2 = copyobj(f1,0);

%% Figure 2 properties
figure(f2)

subplot(2,2,1)
axis([-0.22,0.235,0.19,0.46])
% axis([-0.22,0.235,0.19,0.46])
grid
title('(a) $x$-$y$ plane','Interpreter','latex')
xlabel('$x$ (m)','Interpreter','latex')
ylabel('$y$ (m)','Interpreter','latex')

subplot(2,2,2)
axis([-0.18,1.22,1.5,2.58])
grid
title('(b) $\theta_1$-$\theta_2$ plane','Interpreter','latex')
xlabel('$\theta_1$ (rad)','Interpreter','latex')
ylabel('$\theta_2$ (rad)','Interpreter','latex')

subplot(2,2,3)
axis([-0.15,1.0,1.7,2.4])
grid
title('(c) $\theta_1$-$\theta_2$ plane','Interpreter','latex')
xlabel('$\theta_1$ (rad)','Interpreter','latex')
ylabel('$\theta_2$ (rad)','Interpreter','latex')

subplot(2,2,4)
axis([-0.16,0.24,0.24,0.42])
grid
title('(d) $x$-$y$ plane','Interpreter','latex')
xlabel('$x$ (m)','Interpreter','latex')
ylabel('$y$ (m)','Interpreter','latex')


%% Save Figure 1
filename = './figs/gtg2x2';
filename_eps2 = './figs/gtg2x2_eps2';

print(f1, '-dpdf', '-r600', filename)
print(f1, '-djpeg100', '-r600', filename)
% print(f1, '-deps', '-r600', filename)
% print(f1, '-deps2', '-r600', filename_eps2)
print(f1, '-dsvg', '-r600', filename)

%% Save Figure 2
filename2 = './figs/gtg2x2_zoom';
filename2_eps2 = './figs/gtg2x2_zoom_eps2';
print(f2, '-dpdf', '-r600', filename2)
print(f2, '-djpeg100', '-r600', filename2)
% print(f2, '-deps', '-r600', filename2)
% print(f2, '-deps2', '-r600', filename2_eps2)
print(f2, '-dsvg', '-r600', filename2)

