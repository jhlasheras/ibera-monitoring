#!/bin/bash
# ==========================================================
# Ejecutar plot_ccma_evolution.py vía cron diario (modo estable)
# ==========================================================

#module load anaconda3
#source ~/.bashrc
# Moverse al directorio del script
cd /home/spred/pno/python_tools || exit 1

# Escribir log de inicio
echo "$(date) ▶️ Inicio ejecución CCMA" >> cron_ccma.log

# Ejecutar script Python
python /home/spred/pno/monitoring_operacional/plot_ccma_evolution.py AIB >> /home/spred/pno/monitoring_operacional/cron_ccma.log 2>&1
python /home/spred/pno/monitoring_operacional/plot_ccma_evolution.py AIC >> /home/spred/pno/monitoring_operacional/cron_ccma.log 2>&1
python /home/spred/pno/monitoring_operacional/plot_ccma_evolution.py AIBC_46h11op >> /home/spred/pno/monitoring_operacional/cron_ccma.log 2>&1
python /home/spred/pno/monitoring_operacional/plot_ccma_evolution.py AIN >> /home/spred/pno/monitoring_operacional/cron_ccma.log 2>&
1

cp /MASIVO/pno/monitoring_operacional/figures/*png  /home/tmp/pno/monitoring_operacional/
# Log de finalización
echo "$(date) ✅ Finalización CCMA" >> cron_ccma.log

# Actualizar json con imagenes
python /home/spred/pno/monitoring_operacional/generate_images_json.py  2>&1
# Actualizar fecha en html
HTML_PATH="/home/spred/pno/monitoring_operacional/index.html"
# Fecha actual en formato legible
DATE_STR=$(date -u +"%d %B %Y – %H:%M UTC")
sed -i "s|Última actualización:.*|Última actualización: ${DATE_STR}</p>|" "$HTML_PATH"
