import matplotlib
matplotlib.use('Agg')


import sys
sys.path.append('/home/spred/pno/python_tools/dev_ccma/')
import os

from src.processing.manage_sqlite import *
import argparse

parser = argparse.ArgumentParser(description="Ejecuta el análisis CCMA para un stream de IBERA")
parser.add_argument("stream", choices=["IBERA1", "IBERA2", "IBERA3"], help="Stream a procesar")
args = parser.parse_args()

stream = args.stream
print(f"✅ Ejecutando análisis para rstream {stream}")



def main():
    # Crear carpeta de salida si no existe
#    output_dir = '/home/spred/pno/test_monitoring/Figures_ccma'
    output_dir = '/home/spred/pn70/IBERA/test_monitoring'
    os.makedirs(output_dir, exist_ok=True)
    
    BASE_DIR = F"/MASIVO/pibera/obsmon_ibera/{stream}/extract/ccma"
    # Load all dates
    df_all = load_all_ccma(BASE_DIR, explicit_files=EXPLICIT_FILES)

    if stream == 'IBERA2':
        df_all = df_all[df_all.dtg > datetime(1999,1,1)].reset_index(drop=True)

    # Media móvil de 24h para nobs y bias ponderado
    df_run = add_running_stats(df_all, window="24h", weighted_bias=True, nobs_mode="mean")

    # SYNOP
    vars = ['synop', 'temp', 'aircraft']
    for v in vars:
        try:
            figname = F'{output_dir}/bias_{v}_{stream}_latest.png'
            plot_obname_rows(df_run, obname=v, window="24h", weighted_bias=True, nobs_mode="mean", fill_obs=True, output_fig=figname)
        

            df = df_run.copy()
            for year in sorted(df['dtg'].dt.year.unique()):
                df_year = df[df['dtg'].dt.year == year]
                output_dir_year = F"{output_dir}/{year}"
                os.makedirs(output_dir_year, exist_ok=True)

                for month in sorted(df_year['dtg'].dt.month.unique()):
                    df_month = df_year[df_year['dtg'].dt.month == month]

                    figname = F'{output_dir_year}/bias_{v}_{year}{month:02d}.png'
                    plot_obname_rows(df_month, obname=v, window="24h", weighted_bias=True, nobs_mode="mean", fill_obs=True, output_fig=figname)
    
                df_year.to_parquet(F'/home/spred/pno/test_monitoring/files/ccma_postproc_{year}.parquet', index=False)            
        except:
            print(F"Error: No data for {v}")
            continue

    df.to_parquet(F'/home/spred/pno/test_monitoring/files/ccma_postproc_{stream}_latest.parquet', index=False)

    print("\n🎉 Process completed correctly!")


if __name__ == "__main__":
    main()
