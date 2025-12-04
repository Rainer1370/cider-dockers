define(['backbone.paginator', 'models/mca'], function(PageableCollection, MCA) {

    return PageableCollection.extend({
        url: '/mca',

        model: MCA,
        mode: 'client',
                                      
        state: {
            pageSize: 500,
        },
    })
  
})