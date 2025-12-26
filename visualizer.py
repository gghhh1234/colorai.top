from matplotlib.lines import lineStyles
import matplotlib.pyplot as plt
def plot_analizer(new_spectrum, closest_etalon, closest_data ):
  fig, ax = plt.subplots( figsize=(10, 5))
  x_new, y_new = zip(*new_spectrum)
  x_etalon, y_etalon = zip(*closest_data)
  ax.plot  (x_new, y_new, label="Новый спектр", color="orange", linewidth=2.5)
  ax.plot  (x_etalon, y_etalon, label=f"Эталон ({closest_etalon})", color="black", linestyle="--")
  ax.set_xlabel("Длина волны (нм)")
  ax.set_ylabel("Пропускание (нормализованное)")
  ax.set_title("Сравнение спектров")
  ax.legend()
  ax.grid(True, linestyle = '--', alpha = 0.5)
  return  fig
def  plot_all_etalons(etalons_data):
   fig, ax = plt.subplots( figsize=(10, 6))
   for name, data in etalons_data.items():
      if data:
         x, y = zip(*data)
         ax.plot(x, y, label=name, alpha = 0.8)
   ax.set_xlabel("Длина волны (нм)")
   ax.set_ylabel("Пропускание (нормализованное)")
   ax.set_title("База эталонных спектров (нормализованных)")
   ax.legend()
   ax.grid(True, linestyle = '--', alpha = 0.5)
   return fig
def plot_single(spectrum_data, name, color = 'green'):
  fig, ax  = plt.subplots( figsize=(10, 5))
  x, y = zip(*spectrum_data)
  ax.plot(x, y, label=name, color = color, alpha = 0.6, linewidth= 2)
  ax.set_xlabel("Длина волны (нм)")
  ax.set_ylabel("Пропускание (нормализованное)")
  ax.set_title(f"Спектр {name}")
  ax.legend()
  ax.grid(True, linestyle = '--', alpha = 0.5)
  return fig
  