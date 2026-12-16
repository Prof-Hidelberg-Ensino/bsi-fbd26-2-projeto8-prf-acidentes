package prf.prf.service;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import prf.prf.entities.Acidente;
import prf.prf.entities.Pessoa;
import prf.prf.repository.AcidenteRepository;

import java.util.ArrayList;
import java.util.List;

@Service
public class AcidenteService {

    @Autowired
    private AcidenteRepository acidenteRepository;

    /**
     *
     * @param id
     * @return String classificacao
     *
     * estados Físicos (’Ileso’, ’Lesões Leves’,’Óbito’, ’Lesões Graves’)
     */
    public String definirClassificacao(Long id) {
        Acidente acidente = acidenteRepository.findById(id).orElseThrow();

        List<String> estadosFisicos = acidente.getPessoasEnvolvidas().stream().map(Pessoa::getEstadoFisico).toList();

        if (estadosFisicos.stream().anyMatch(estadoFisico -> estadoFisico != null && estadoFisico.equalsIgnoreCase("Óbito"))
        ) {
            return "Com Vítimas Fatais";
        }
        else if (estadosFisicos.stream().anyMatch(estadoFisico -> estadoFisico!=null &&
                    (estadoFisico.equalsIgnoreCase("Lesões Leves")
                    || estadoFisico.equalsIgnoreCase("Lesões Graves")))){
            return "Com Vítimas Feridas";

        } else if (estadosFisicos.stream().anyMatch(estadoFisico -> estadoFisico!=null && estadoFisico.equalsIgnoreCase("Ileso"))) {
            return "Sem Vítimas";
        }
        return null;


    }
}
