from setuptools import setup
import os
from glob import glob

package_name = 'my_bot_controller'

setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    data_files=[
        # Registra o pacote no índice do ament
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        # Instala o package.xml
        ('share/' + package_name, ['package.xml']),
        
        # Instala todos os arquivos de LAUNCH
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        
        # Instala todos os arquivos de CONFIG (ex: parâmetros .yaml)
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='andre',
    maintainer_email='andre@todo.todo',
    description='Hardware base do robo aspirador (motores, odom, sensores)',
    license='TODO: License declaration',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            # Sintaxe: 'nome_executavel = pacote.nome_arquivo_py:funcao'
            
            # Nó de controle dos motores
            'motor_driver = my_bot_controller.motor_driver:main',
            
            # Nós auxiliares (Note que aqui o arquivo python deve ter _node no final se você criou assim)
            'vacuum = my_bot_controller.vacuum_node:main',
            'battery = my_bot_controller.battery_node:main',
            'ir = my_bot_controller.ir_node:main',
            
            # Nó de teste/extra
            'barata = my_bot_controller.barata:main',
        ],
    },
)
