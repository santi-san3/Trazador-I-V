%LEE LOS DATOS DE EXEL
clear all;
data1 = xlsread('325W_1k.xlsx');
x1 = data1(:,1);
y1 = data1(:,2);
p1 = x1.*y1;
[mx1,index1]=max(p1);


%CALCULA MPPT PARA CADA GRÁFICA

%GRAFICA
plot(x1,p1,'LineWidth',1.5);


title('PV 325W - 1000W/m2');
xlabel('Voltaje[Volt]'); 
ylabel('Potencia[W]');
legend({'25°C'},'Location','best');
hold on;
scatter(x1(index1),mx1,'filled');

grid on
hold off