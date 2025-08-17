	      if (HAL_UART_Receive(&huart2, &dato_rx, 1, 1000) == HAL_OK)
	      {
	        // Enviar el mismo dato de vuelta

	        if(dato_rx==50)
	        {
	        	HAL_Delay(500);
	  		  sprintf(val, "%u\n",2);
	  		  HAL_UART_Transmit(&huart2, (uint8_t*)val, strlen(val), 1000);
	        }
	        else{
	            HAL_Delay(500);
		  		  sprintf(val, "%u\n",1);
		  		  HAL_UART_Transmit(&huart2, (uint8_t*)val, strlen(val), 1000);
	        }
	      }
		  sprintf(val, "%u\n",0);
		  HAL_UART_Transmit(&huart2, (uint8_t*)val, strlen(val), 1000);
	      HAL_Delay(500);


envia valor adc
	  /*
	  HAL_ADC_PollForConversion(&hadc1, HAL_MAX_DELAY);
	  adcin=HAL_ADC_GetValue(&hadc1);
	  sprintf(val, "%u\n",adcin);
	  HAL_UART_Transmit(&huart2, (uint8_t*)val, strlen(val), HAL_MAX_DELAY);
	  HAL_Delay(500);*/